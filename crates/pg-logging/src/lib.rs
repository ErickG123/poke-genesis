//! Dependency-free structured JSONL logging adapter for EventEnvelope v1.

use std::io::{self, Write};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::OnceLock;
use std::time::{Instant, SystemTime, UNIX_EPOCH};

const SCHEMA_VERSION: &str = "1.0.0";
static EVENT_COUNTER: AtomicU64 = AtomicU64::new(0);
static MONOTONIC_START: OnceLock<Instant> = OnceLock::new();

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Severity {
    Debug,
    Info,
    Warning,
    Error,
    Critical,
}

impl Severity {
    fn as_str(self) -> &'static str {
        match self {
            Self::Debug => "debug",
            Self::Info => "info",
            Self::Warning => "warning",
            Self::Error => "error",
            Self::Critical => "critical",
        }
    }
}

#[derive(Clone, Debug, Default, Eq, PartialEq)]
pub struct LogContext {
    pub run_id: Option<String>,
    pub episode_id: Option<String>,
    pub step_id: Option<String>,
    pub frame_id: Option<String>,
    pub branch_id: Option<String>,
    pub correlation_id: Option<String>,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct LogError {
    pub error_type: String,
    pub message: String,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct LogRecord {
    pub severity: Severity,
    pub message: String,
    pub context: LogContext,
    pub error: Option<LogError>,
}

pub struct StructuredLogger<W: Write> {
    source: String,
    logger: String,
    sink: W,
}

impl<W: Write> StructuredLogger<W> {
    pub fn new(source: impl Into<String>, logger: impl Into<String>, sink: W) -> io::Result<Self> {
        let source = source.into();
        let logger = logger.into();
        if source.trim().is_empty() || logger.trim().is_empty() {
            return Err(io::Error::new(
                io::ErrorKind::InvalidInput,
                "source and logger must be nonempty",
            ));
        }
        Ok(Self {
            source,
            logger,
            sink,
        })
    }

    pub fn log(&mut self, record: &LogRecord) -> io::Result<()> {
        let timestamp = utc_timestamp(SystemTime::now());
        let monotonic_ns = MONOTONIC_START
            .get_or_init(Instant::now)
            .elapsed()
            .as_nanos();
        let counter = EVENT_COUNTER.fetch_add(1, Ordering::Relaxed);
        let event_id = format!(
            "event-log-rust-{}-{counter}",
            timestamp.replace(['-', ':', '.'], "")
        );
        let mut fields = vec![
            format!("\"event_id\":{}", quote(&event_id)),
            "\"event_type\":\"application_log\"".to_owned(),
            format!("\"schema_version\":{}", quote(SCHEMA_VERSION)),
            format!("\"timestamp_utc\":{}", quote(&timestamp)),
            format!("\"monotonic_ns\":{monotonic_ns}"),
            format!(
                "\"run_id\":{}",
                optional_string(record.context.run_id.as_deref())
            ),
            format!(
                "\"episode_id\":{}",
                optional_string(record.context.episode_id.as_deref())
            ),
            format!(
                "\"step_id\":{}",
                optional_string(record.context.step_id.as_deref())
            ),
            format!(
                "\"frame_id\":{}",
                optional_string(record.context.frame_id.as_deref())
            ),
            format!(
                "\"branch_id\":{}",
                optional_string(record.context.branch_id.as_deref())
            ),
            format!(
                "\"correlation_id\":{}",
                optional_string(record.context.correlation_id.as_deref())
            ),
            format!("\"source\":{}", quote(&redact_text(&self.source))),
            format!("\"severity\":{}", quote(record.severity.as_str())),
            format!(
                "\"provenance\":{{\"kind\":\"application_log\",\"logger\":{}}}",
                quote(&redact_text(&self.logger))
            ),
        ];
        let mut payload = vec![format!(
            "\"message\":{}",
            quote(&redact_text(&record.message))
        )];
        if let Some(error) = &record.error {
            payload.push(format!(
                "\"error\":{{\"type\":{},\"message\":{}}}",
                quote(&error.error_type),
                quote(&redact_text(&error.message)),
            ));
        }
        fields.push(format!("\"payload\":{{{}}}", payload.join(",")));
        writeln!(self.sink, "{{{}}}", fields.join(","))
    }

    pub fn into_inner(self) -> W {
        self.sink
    }
}

fn optional_string(value: Option<&str>) -> String {
    value.map(quote).unwrap_or_else(|| "null".to_owned())
}

fn quote(value: &str) -> String {
    let mut result = String::from("\"");
    for character in value.chars() {
        match character {
            '"' => result.push_str("\\\""),
            '\\' => result.push_str("\\\\"),
            '\n' => result.push_str("\\n"),
            '\r' => result.push_str("\\r"),
            '\t' => result.push_str("\\t"),
            character if character <= '\u{001f}' => {
                result.push_str(&format!("\\u{:04x}", character as u32));
            }
            character => result.push(character),
        }
    }
    result.push('"');
    result
}

fn redact_text(value: &str) -> String {
    let lower = value.to_ascii_lowercase();
    let bytes = lower.as_bytes();
    let windows_path = bytes.windows(3).any(|part| {
        part[0].is_ascii_alphabetic() && part[1] == b':' && (part[2] == b'\\' || part[2] == b'/')
    });
    let unc_path = value.starts_with("\\\\");
    let unix_private_path = lower.contains("/users/") || lower.contains("/home/");
    if windows_path || unc_path || unix_private_path {
        "[REDACTED_PATH]".to_owned()
    } else {
        value.to_owned()
    }
}

fn utc_timestamp(now: SystemTime) -> String {
    let duration = now.duration_since(UNIX_EPOCH).unwrap_or_default();
    let seconds = duration.as_secs();
    let days = (seconds / 86_400) as i64;
    let seconds_of_day = seconds % 86_400;
    let (year, month, day) = civil_from_days(days);
    let hour = seconds_of_day / 3_600;
    let minute = (seconds_of_day % 3_600) / 60;
    let second = seconds_of_day % 60;
    let millis = duration.subsec_millis();
    format!("{year:04}-{month:02}-{day:02}T{hour:02}:{minute:02}:{second:02}.{millis:03}Z")
}

fn civil_from_days(days_since_epoch: i64) -> (i64, i64, i64) {
    let shifted = days_since_epoch + 719_468;
    let era = if shifted >= 0 {
        shifted
    } else {
        shifted - 146_096
    } / 146_097;
    let day_of_era = shifted - era * 146_097;
    let year_of_era =
        (day_of_era - day_of_era / 1_460 + day_of_era / 36_524 - day_of_era / 146_096) / 365;
    let mut year = year_of_era + era * 400;
    let day_of_year = day_of_era - (365 * year_of_era + year_of_era / 4 - year_of_era / 100);
    let month_prime = (5 * day_of_year + 2) / 153;
    let day = day_of_year - (153 * month_prime + 2) / 5 + 1;
    let month = month_prime + if month_prime < 10 { 3 } else { -9 };
    year += i64::from(month <= 2);
    (year, month, day)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn emits_envelope_v1_context_and_redacts_private_paths() {
        let mut logger =
            StructuredLogger::new("desktop-rust", "SessionService", Vec::new()).unwrap();
        let record = LogRecord {
            severity: Severity::Warning,
            message: "failed at C:\\Users\\someone\\save.state".to_owned(),
            context: LogContext {
                run_id: Some("run-test001".into()),
                correlation_id: Some("corr-test001".into()),
                ..Default::default()
            },
            error: Some(LogError {
                error_type: "io::Error".into(),
                message: "private /home/erick/rom.gba".into(),
            }),
        };
        logger.log(&record).unwrap();
        let line = String::from_utf8(logger.into_inner()).unwrap();
        assert!(line.starts_with("{\"event_id\":\"event-log-rust-"));
        assert!(line.contains("\"event_type\":\"application_log\""));
        assert!(line.contains("\"schema_version\":\"1.0.0\""));
        assert!(line.contains("\"run_id\":\"run-test001\""));
        assert!(line.contains("\"correlation_id\":\"corr-test001\""));
        assert!(line.contains("\"message\":\"[REDACTED_PATH]\""));
        assert!(line.contains("\"message\":\"[REDACTED_PATH]\""));
        assert!(!line.contains("someone") && !line.contains("erick"));
        assert!(line.contains("\"timestamp_utc\":\"20"));
    }

    #[test]
    fn json_encoder_escapes_controls_and_rejects_empty_logger_identity() {
        assert_eq!(quote("a\"b\n"), "\"a\\\"b\\n\"");
        assert!(StructuredLogger::new("", "logger", Vec::new()).is_err());
    }
}
