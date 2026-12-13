"""Local NDJSON JSON-RPC backend process for the Tauri desktop control plane."""

from __future__ import annotations

import json
import os
import sys
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.event_logging import configure_json_logging
from pokegenesis.mgba_adapter import MGBALuaAdapter
from pokegenesis.sessions import SessionManager, SessionMode

PROTOCOL_VERSION = "1.0.0"
MAX_LINE_BYTES = 1024 * 1024
logger = configure_json_logging(logger_name="pokegenesis.pg05_backend")


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _atomic_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    with temporary.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, sort_keys=True)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


class DesktopBackend:
    def __init__(self, root: Path = ROOT, *, bridge_timeout_seconds: float = 180.0) -> None:
        self.root = root.resolve()
        self.bridge_timeout_seconds = bridge_timeout_seconds
        self._lock = threading.RLock()
        self._adapter: MGBALuaAdapter | None = None
        self._manager: SessionManager | None = None
        self._run_dir: Path | None = None
        self._connector: threading.Thread | None = None
        self._cancel_connect = threading.Event()
        self._shutdown = False
        self._state = "STOPPED"
        self._error_type: str | None = None
        self._session_id: str | None = None

    def dispatch(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        if method in {"system.health", "system.heartbeat"}:
            return self.health()
        if method == "session.start":
            return self.start_session()
        if method == "session.action":
            return self.action(params)
        if method == "session.pause":
            return self.pause()
        if method == "session.resume":
            return self.resume()
        if method == "session.stop":
            return self.stop("desktop_stop")
        if method == "system.cancel":
            return self.stop("desktop_cancel")
        if method == "system.shutdown":
            result = self.stop("desktop_shutdown")
            self._shutdown = True
            return {**result, "status": "SHUTTING_DOWN"}
        raise RpcError(-32601, "method not found", {"method": method})

    def health(self) -> dict[str, Any]:
        with self._lock:
            if self._state == "WAITING_FOR_SCRIPT":
                emulator_state = "CONNECTING"
            elif self._state in {"RUNNING", "PAUSED"}:
                emulator_state = "CONNECTED"
            else:
                emulator_state = "DISCONNECTED"
            return {
                "backend": "python-session-backend",
                "backend_status": "healthy" if not self._shutdown else "stopping",
                "protocol_version": PROTOCOL_VERSION,
                "python_version": sys.version.split()[0],
                "session_state": self._state,
                "session_id": self._session_id,
                "run_id": self._run_dir.name if self._run_dir else None,
                "emulator_state": emulator_state,
                "simulated": False if emulator_state == "CONNECTED" else None,
                "error_type": self._error_type,
            }

    def start_session(self) -> dict[str, Any]:
        with self._lock:
            if self._shutdown:
                raise RpcError(-32010, "backend is shutting down")
            if self._state in {"WAITING_FOR_SCRIPT", "RUNNING", "PAUSED"}:
                return {"status": self._state, "idempotent": True, "session_id": self._session_id,
                        "run_id": self._run_dir.name if self._run_dir else None,
                        "script_path": str(self._adapter.bridge_script) if self._adapter else None}
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            run_dir = self.root / ".local" / "runs" / f"run-pg05-desktop-{stamp}-{uuid.uuid4().hex[:8]}"
            run_dir.mkdir(parents=True, exist_ok=False)
            adapter = MGBALuaAdapter(run_dir / "backend", timeout_seconds=self.bridge_timeout_seconds)
            script = adapter.prepare()
            self._adapter = adapter
            self._manager = None
            self._run_dir = run_dir
            self._session_id = None
            self._error_type = None
            self._cancel_connect.clear()
            self._state = "WAITING_FOR_SCRIPT"
            _atomic_json(run_dir / "run-card.json", {
                "schema_version": "1.0.0", "run_id": run_dir.name, "kind": "manual_session",
                "mode": "manual", "status": "WAITING_FOR_SCRIPT", "simulated": None,
                "backend": "mGBA Lua TCP loopback", "created_at_utc": _utc_now(),
                "limitations": ["ROM identity and emulator connection remain unknown until the bridge handshake."],
                "privacy": "private local artifact; not for Git",
            })
            connector = threading.Thread(target=self._connect_and_start, args=(adapter, run_dir),
                                         name="pg05-mgba-connector", daemon=True)
            self._connector = connector
            connector.start()
            logger.info("desktop_session_waiting_for_script", extra={
                "source": "pg05_backend", "correlation_id": run_dir.name,
            })
            return {
                "status": "WAITING_FOR_SCRIPT", "protocol_version": PROTOCOL_VERSION,
                "run_id": run_dir.name, "session_id": None, "script_path": str(script),
                "instructions": "mGBA bridge is not connected. Load this script in mGBA Tools > Scripting within 180 seconds.",
                "simulated": None,
            }

    def _connect_and_start(self, adapter: MGBALuaAdapter, run_dir: Path) -> None:
        try:
            adapter.open()
            if self._cancel_connect.is_set():
                return
            manager = SessionManager(adapter, run_dir / "session", mode=SessionMode.MANUAL,
                                     authority="desktop-ui", metadata={"run_id": run_dir.name, "source": "pg05_desktop"})
            manager.start()
            with self._lock:
                self._manager = manager
                self._session_id = manager.session_id
                self._state = "RUNNING"
                self._error_type = None
            logger.info("desktop_session_started", extra={
                "source": "pg05_backend", "run_id": run_dir.name,
                "episode_id": manager.session_id, "correlation_id": manager.session_id,
            })
            _atomic_json(run_dir / "run-card.json", {
                "schema_version": "1.0.0", "run_id": run_dir.name, "kind": "manual_session",
                "mode": "manual", "status": "RUNNING", "session_id": manager.session_id,
                "simulated": False, "emulator_build": "unknown",
                "started_at_utc": _utc_now(), "backend": "mGBA Lua TCP loopback",
                "privacy": "private local artifact; not for Git",
            })
        except BaseException as error:  # noqa: BLE001 - always finish the connection state machine on thread failure.
            with self._lock:
                if self._cancel_connect.is_set():
                    self._state = "STOPPED"
                    return
                self._state = "FAILED"
                self._error_type = type(error).__name__
            logger.error("desktop_bridge_connection_failed", extra={
                "source": "pg05_backend", "correlation_id": run_dir.name,
                "error_type": type(error).__name__,
            })
            adapter.close()
            _atomic_json(run_dir / "run-card.json", {
                "schema_version": "1.0.0", "run_id": run_dir.name, "kind": "manual_session",
                "mode": "manual", "status": "FAILED", "simulated": None,
                "error_type": type(error).__name__, "ended_at_utc": _utc_now(),
                "limitations": ["mGBA bridge did not connect before its timeout."],
                "privacy": "private local artifact; not for Git",
            })

    def action(self, params: dict[str, Any]) -> dict[str, Any]:
        mask = params.get("button_mask")
        frames = params.get("hold_frames")
        if isinstance(mask, bool) or not isinstance(mask, int):
            raise RpcError(-32602, "button_mask must be an integer")
        if isinstance(frames, bool) or not isinstance(frames, int) or not 1 <= frames <= 3600:
            raise RpcError(-32602, "hold_frames must be between 1 and 3600")
        with self._lock:
            manager = self._manager
        if manager is None:
            raise RpcError(-32020, "no live mGBA session is connected", self.health())
        try:
            event = manager.act(mask, frames, controller="desktop-ui", action_id=params.get("action_id"))
        except (ValueError, RuntimeError) as error:
            raise RpcError(-32021, str(error)) from error
        return {"status": "ACTION_RECORDED", "action_id": event["action_id"],
                "previous_frame": event["previous_frame"], "next_frame": event["next_frame"],
                "frame_sha256": event["frame_sha256"], "simulated": event["simulated"]}

    def pause(self) -> dict[str, Any]:
        with self._lock:
            manager = self._manager
        if manager is None:
            raise RpcError(-32020, "no live mGBA session is connected", self.health())
        manager.pause()
        with self._lock:
            self._state = "PAUSED"
        return {"status": "PAUSED", "session_id": manager.session_id}

    def resume(self) -> dict[str, Any]:
        with self._lock:
            manager = self._manager
        if manager is None:
            raise RpcError(-32020, "no live mGBA session is connected", self.health())
        manager.resume()
        with self._lock:
            self._state = "RUNNING"
        return {"status": "RUNNING", "session_id": manager.session_id}

    def stop(self, reason: str) -> dict[str, Any]:
        with self._lock:
            state, manager, adapter, run_dir = self._state, self._manager, self._adapter, self._run_dir
            self._cancel_connect.set()
        if manager is not None and state in {"RUNNING", "PAUSED"}:
            try:
                manager.stop(reason)
            except (RuntimeError, OSError) as error:
                logger.warning("desktop_session_stop_failed", extra={
                    "source": "pg05_backend", "correlation_id": manager.session_id,
                    "error_type": type(error).__name__,
                })
        if adapter is not None:
            adapter.close()
        with self._lock:
            self._state = "STOPPED"
            self._manager = None
            self._adapter = None
            self._session_id = None
        if run_dir is not None:
            run_card_path = run_dir / "run-card.json"
            if run_card_path.is_file():
                run_card = json.loads(run_card_path.read_text(encoding="utf-8"))
                if state != "FAILED":
                    run_card["status"] = "COMPLETED" if manager is not None else "STOPPED"
                    run_card["ended_at_utc"] = _utc_now()
                    run_card["stop_reason"] = reason
                _atomic_json(run_card_path, run_card)
        return {"status": "STOPPED", "previous_state": state,
                "run_id": run_dir.name if run_dir else None}


class RpcError(Exception):
    def __init__(self, code: int, message: str, data: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.data = data


def _response(request_id: str, *, result: dict[str, Any] | None = None,
              error: RpcError | None = None) -> dict[str, Any]:
    value: dict[str, Any] = {"jsonrpc": "2.0", "protocol_version": PROTOCOL_VERSION, "id": request_id}
    if error is not None:
        details: dict[str, Any] = {"code": error.code, "message": str(error)}
        if error.data is not None:
            details["data"] = error.data
        value["error"] = details
    else:
        value["result"] = result or {}
    return value


def serve(backend: DesktopBackend | None = None, *, stdin: Any = None, stdout: Any = None) -> int:
    service = backend or DesktopBackend()
    source = stdin or sys.stdin.buffer
    sink = stdout or sys.stdout
    while True:
        line = source.readline(MAX_LINE_BYTES + 1)
        if not line:
            break
        if len(line) > MAX_LINE_BYTES or not line.endswith(b"\n"):
            logger.error("desktop_ipc_line_limit_or_truncation", extra={"source": "pg05_backend"})
            return 2
        request_id = "invalid-request"
        try:
            message = json.loads(line.decode("utf-8"))
            if not isinstance(message, dict):
                raise RpcError(-32600, "request must be an object")
            request_id = message.get("id") if isinstance(message.get("id"), str) else request_id
            if message.get("jsonrpc") != "2.0" or message.get("protocol_version") != PROTOCOL_VERSION:
                raise RpcError(-32098, "unsupported protocol version", {"supported": PROTOCOL_VERSION})
            if not isinstance(message.get("id"), str) or not isinstance(message.get("method"), str) or not isinstance(message.get("params"), dict):
                raise RpcError(-32600, "request requires string id/method and object params")
            result = service.dispatch(message["method"], message["params"])
            response = _response(request_id, result=result)
        except RpcError as error:
            response = _response(request_id, error=error)
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            response = _response(request_id, error=RpcError(-32700, "invalid JSON", {"error_type": type(error).__name__}))
        except BaseException as error:
            logger.exception("desktop_ipc_request_failed", extra={"source": "pg05_backend", "correlation_id": request_id})
            response = _response(request_id, error=RpcError(-32603, "internal backend error", {"error_type": type(error).__name__}))
        sink.write(json.dumps(response, ensure_ascii=False, separators=(",", ":")) + "\n")
        sink.flush()
        if service._shutdown:
            break
    service.stop("backend_pipe_closed")
    return 0


if __name__ == "__main__":
    raise SystemExit(serve())
