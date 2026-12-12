use std::io::{BufRead, BufReader, BufWriter, Read, Write};
use std::path::PathBuf;
use std::process::{Child, ChildStdin, Stdio};
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::sync::mpsc::{self, Receiver};
use std::sync::{Mutex, MutexGuard};
use std::thread;
use std::time::{Duration, Instant};

use pg_logging::{LogContext, LogRecord, Severity, StructuredLogger};
use serde_json::{Value, json};
use tauri::Emitter;

const IPC_VERSION: &str = "1.0.0";
const MAX_LINE_BYTES: usize = 1024 * 1024;
const MAX_PENDING_REQUESTS: usize = 16;
const RESPONSE_TIMEOUT: Duration = Duration::from_secs(20);
const STDOUT_BUFFER_LINES: usize = 32;
struct BackendWorker {
    child: Child,
    stdin: BufWriter<ChildStdin>,
    stdout_lines: Receiver<Result<String, String>>,
    next_id: u64,
}

impl BackendWorker {
    fn spawn(app: tauri::AppHandle) -> Result<Self, String> {
        let manifest_dir = PathBuf::from(env!("CARGO_MANIFEST_DIR"));
        let root = manifest_dir
            .join("../../..")
            .canonicalize()
            .map_err(|error| format!("cannot resolve repository root: {error}"))?;
        let script = root.join("scripts/pg05_backend.py");
        if !script.is_file() {
            return Err("PG-05 Python backend script is missing".to_owned());
        }
        let python = std::env::var_os("POKEGENESIS_PYTHON").unwrap_or_else(|| "python".into());
        let mut child = std::process::Command::new(python)
            .arg("-I")
            .arg("-u")
            .arg("-X")
            .arg("utf8")
            .arg(&script)
            .current_dir(&root)
            .env("POKEGENESIS_ROOT", &root)
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::piped())
            .spawn()
            .map_err(|error| format!("could not start local Python backend: {error}"))?;
        let stdin = child
            .stdin
            .take()
            .ok_or("Python backend stdin was not created")?;
        let stdout = child
            .stdout
            .take()
            .ok_or("Python backend stdout was not created")?;
        let stderr = child
            .stderr
            .take()
            .ok_or("Python backend stderr was not created")?;
        let (line_sender, stdout_lines) = mpsc::sync_channel(STDOUT_BUFFER_LINES);
        thread::Builder::new()
            .name("pg05-python-stdout".into())
            .spawn(move || {
                let mut reader = BufReader::new(stdout);
                loop {
                    let mut bytes = Vec::with_capacity(4096);
                    let result = reader
                        .by_ref()
                        .take((MAX_LINE_BYTES + 1) as u64)
                        .read_until(b'\n', &mut bytes);
                    match result {
                        Ok(0) => break,
                        Ok(length) if length <= MAX_LINE_BYTES && bytes.ends_with(b"\n") => {
                            let line = match String::from_utf8(bytes) {
                                Ok(line) => line,
                                Err(_) => {
                                    let _ = line_sender
                                        .send(Err("Python backend stdout contained invalid UTF-8"
                                            .to_owned()));
                                    break;
                                }
                            };
                            if line_sender.send(Ok(line)).is_err() {
                                break;
                            }
                        }
                        Ok(_) => {
                            let _ = line_sender
                                .send(Err("Python backend stdout exceeded the 1 MiB line limit"
                                    .to_owned()));
                            break;
                        }
                        Err(error) => {
                            let _ = line_sender
                                .send(Err(format!("Python backend stdout read failed: {error}")));
                            break;
                        }
                    }
                }
            })
            .map_err(|error| format!("could not start Python stdout reader: {error}"))?;
        let log_app = app.clone();
        thread::Builder::new()
            .name("pg05-python-stderr".into())
            .spawn(move || {
                let reader = BufReader::new(stderr);
                for line in reader.lines() {
                    match line {
                        Ok(value) if value.len() <= MAX_LINE_BYTES => {
                            let payload = serde_json::from_str::<Value>(&value)
                                .unwrap_or_else(|_| json!({"message": "backend emitted a non-JSON stderr line", "severity": "warning"}));
                            let _ = log_app.emit("pg-log", payload);
                        }
                        Ok(_) => {
                            let _ = log_app.emit("pg-log", json!({"severity":"error","message":"backend stderr line exceeded 1 MiB"}));
                            break;
                        }
                        Err(_) => break,
                    }
                }
            })
            .map_err(|error| format!("could not start Python stderr reader: {error}"))?;
        let worker = Self {
            child,
            stdin: BufWriter::new(stdin),
            stdout_lines,
            next_id: 1,
        };
        emit_log(&app, Severity::Info, "python_backend_process_started", None);
        Ok(worker)
    }

    fn exchange(
        &mut self,
        app: &tauri::AppHandle,
        method: &str,
        params: Value,
        cancel_requested: &AtomicBool,
        request_active: &AtomicBool,
    ) -> Result<Value, String> {
        if self
            .child
            .try_wait()
            .map_err(|error| error.to_string())?
            .is_some()
        {
            return Err("Python backend process has exited".to_owned());
        }
        let id = format!("desktop-{}", self.next_id);
        self.next_id += 1;
        let envelope = json!({
            "jsonrpc": "2.0", "protocol_version": IPC_VERSION, "id": id,
            "method": method, "params": params,
        });
        let mut line = serde_json::to_vec(&envelope).map_err(|error| error.to_string())?;
        if line.len() > MAX_LINE_BYTES {
            return Err("IPC request exceeds the 1 MiB line limit".to_owned());
        }
        line.push(b'\n');
        request_active.store(true, Ordering::Release);
        cancel_requested.store(false, Ordering::Release);
        let _active = ActiveRequest(request_active);
        self.stdin
            .write_all(&line)
            .map_err(|error| format!("backend pipe write failed: {error}"))?;
        self.stdin
            .flush()
            .map_err(|error| format!("backend pipe flush failed: {error}"))?;
        let deadline = Instant::now() + RESPONSE_TIMEOUT;
        loop {
            if cancel_requested.swap(false, Ordering::AcqRel) {
                let _ = self.child.kill();
                emit_log(
                    app,
                    Severity::Warning,
                    "python_backend_request_cancelled_and_process_terminated",
                    None,
                );
                return Err("backend request cancelled; Python process stopped".to_owned());
            }
            let remaining = deadline.saturating_duration_since(Instant::now());
            if remaining.is_zero() {
                let _ = self.child.kill();
                emit_log(
                    app,
                    Severity::Error,
                    "python_backend_request_timed_out_and_process_terminated",
                    None,
                );
                return Err("Python backend request timed out after 20 seconds".to_owned());
            }
            match self
                .stdout_lines
                .recv_timeout(remaining.min(Duration::from_millis(50)))
            {
                Ok(Err(error)) => {
                    let _ = self.child.kill();
                    return Err(error);
                }
                Ok(Ok(response_line)) => {
                    let message: Value = serde_json::from_str(&response_line).map_err(|error| {
                        format!("Python backend returned invalid JSON: {error}")
                    })?;
                    if message.get("protocol_version").and_then(Value::as_str) != Some(IPC_VERSION)
                    {
                        let _ = self.child.kill();
                        return Err("Python backend protocol version mismatch".to_owned());
                    }
                    if message.get("id").is_none() {
                        let _ = app.emit("backend-event", message);
                        continue;
                    }
                    if message.get("id").and_then(Value::as_str) != Some(id.as_str()) {
                        let _ = self.child.kill();
                        return Err(
                            "Python backend response ID does not match the request".to_owned()
                        );
                    }
                    if let Some(error) = message.get("error") {
                        let text = error
                            .get("message")
                            .and_then(Value::as_str)
                            .unwrap_or("backend request failed");
                        return Err(text.to_owned());
                    }
                    return message
                        .get("result")
                        .cloned()
                        .ok_or_else(|| "Python backend response omitted result".to_owned());
                }
                Err(mpsc::RecvTimeoutError::Timeout) => continue,
                Err(mpsc::RecvTimeoutError::Disconnected) => {
                    let _ = self.child.kill();
                    return Err("Python backend stdout closed before a response".to_owned());
                }
            }
        }
    }

    fn graceful_shutdown(&mut self, app: &tauri::AppHandle) {
        let _ = self.exchange(
            app,
            "system.shutdown",
            json!({}),
            &AtomicBool::new(false),
            &AtomicBool::new(false),
        );
        let deadline = Instant::now() + Duration::from_secs(2);
        loop {
            match self.child.try_wait() {
                Ok(Some(_)) => break,
                Ok(None) if Instant::now() < deadline => thread::sleep(Duration::from_millis(25)),
                _ => {
                    let _ = self.child.kill();
                    let _ = self.child.wait();
                    emit_log(
                        app,
                        Severity::Warning,
                        "python_backend_forced_termination_after_shutdown_timeout",
                        None,
                    );
                    break;
                }
            }
        }
    }
}

impl Drop for BackendWorker {
    fn drop(&mut self) {
        if self.child.try_wait().ok().flatten().is_none() {
            let _ = self.child.kill();
            let _ = self.child.wait();
        }
    }
}

struct ActiveRequest<'a>(&'a AtomicBool);

impl Drop for ActiveRequest<'_> {
    fn drop(&mut self) {
        self.0.store(false, Ordering::Release);
    }
}

struct PendingRequest<'a>(&'a AtomicUsize);

impl Drop for PendingRequest<'_> {
    fn drop(&mut self) {
        self.0.fetch_sub(1, Ordering::AcqRel);
    }
}

pub(crate) struct BackendSupervisor {
    app: tauri::AppHandle,
    worker: Mutex<Option<BackendWorker>>,
    pending: AtomicUsize,
    request_active: AtomicBool,
    cancel_requested: AtomicBool,
}

impl BackendSupervisor {
    pub(crate) fn new(app: tauri::AppHandle) -> Self {
        Self {
            app,
            worker: Mutex::new(None),
            pending: AtomicUsize::new(0),
            request_active: AtomicBool::new(false),
            cancel_requested: AtomicBool::new(false),
        }
    }

    fn lock(&self) -> Result<MutexGuard<'_, Option<BackendWorker>>, String> {
        self.worker
            .lock()
            .map_err(|_| "backend supervisor lock is poisoned".to_owned())
    }

    pub(crate) fn rpc(&self, method: &str, params: Value) -> Result<Value, String> {
        let count = self.pending.fetch_add(1, Ordering::AcqRel) + 1;
        if count > MAX_PENDING_REQUESTS {
            self.pending.fetch_sub(1, Ordering::AcqRel);
            emit_log(
                &self.app,
                Severity::Warning,
                "desktop_ipc_backpressure_rejected_request",
                None,
            );
            return Err(
                "backend request queue is full; retry after current work completes".to_owned(),
            );
        }
        let _pending = PendingRequest(&self.pending);
        let mut worker = self.lock()?;
        let exited = worker
            .as_mut()
            .and_then(|current| current.child.try_wait().ok().flatten())
            .is_some();
        if exited {
            worker.take();
        }
        if worker.is_none() {
            *worker = Some(BackendWorker::spawn(self.app.clone())?);
        }
        worker.as_mut().expect("worker was created").exchange(
            &self.app,
            method,
            params,
            &self.cancel_requested,
            &self.request_active,
        )
    }

    pub(crate) fn cancel(&self) -> Result<Value, String> {
        if self.request_active.load(Ordering::Acquire) {
            self.cancel_requested.store(true, Ordering::Release);
            return Ok(json!({"status":"CANCEL_REQUESTED"}));
        }
        self.rpc("system.cancel", json!({}))
    }

    pub(crate) fn shutdown(&self) {
        if let Ok(mut worker) = self.lock()
            && let Some(mut active) = worker.take()
        {
            active.graceful_shutdown(&self.app);
        }
    }
}

fn emit_log(
    app: &tauri::AppHandle,
    severity: Severity,
    message: &str,
    context: Option<LogContext>,
) {
    let Ok(mut logger) = StructuredLogger::new("desktop-tauri", "BackendSupervisor", Vec::new())
    else {
        return;
    };
    let record = LogRecord {
        severity,
        message: message.to_owned(),
        context: context.unwrap_or_default(),
        error: None,
    };
    if logger.log(&record).is_ok()
        && let Ok(event) = serde_json::from_slice::<Value>(&logger.into_inner())
    {
        let _ = app.emit("pg-log", event);
    }
}
