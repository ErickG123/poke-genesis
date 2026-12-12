/** Framework-free logger adapter for Angular desktop code; emits EventEnvelope v1 JSONL. */

export type LogSeverity = 'debug' | 'info' | 'warning' | 'error' | 'critical';

export interface LogContext {
  run_id?: string | null;
  episode_id?: string | null;
  step_id?: string | null;
  frame_id?: string | null;
  branch_id?: string | null;
  correlation_id?: string | null;
}

export interface LogEntryInput extends LogContext {
  source: string;
  logger: string;
  severity: LogSeverity;
  message: string;
  error?: { type: string; message: string } | null;
}

const privateKeyParts = [
  'path',
  'rom_sha',
  'rom_id',
  'snapshot',
  'savestate',
  'pixels',
  'blob_ref',
];
const windowsPath = /(?:[a-z]:[\\/]|\\\\[^\\]+\\)/i;
const unixPrivatePath = /\/(?:users|home)\//i;

function redact(value: unknown, key = ''): unknown {
  if (privateKeyParts.some((part) => key.toLowerCase().includes(part))) return '[REDACTED]';
  if (typeof value === 'string') {
    return windowsPath.test(value) || unixPrivatePath.test(value) ? '[REDACTED_PATH]' : value;
  }
  if (Array.isArray(value)) return value.map((item) => redact(item));
  if (value !== null && typeof value === 'object') {
    return Object.fromEntries(
      Object.entries(value)
        .filter(([name]) => !privateKeyParts.some((part) => name.toLowerCase().includes(part)))
        .map(([name, item]) => [name, redact(item, name)]),
    );
  }
  return value;
}

export function createLogEnvelope(
  input: LogEntryInput,
  options: { now?: () => string; eventId?: () => string } = {},
): Record<string, unknown> {
  const now = options.now ?? (() => new Date().toISOString());
  const eventId = options.eventId ?? (() => globalThis.crypto.randomUUID());
  const { source, logger, severity, message, error, ...context } = input;
  const payload: Record<string, unknown> = { message };
  if (error) payload['error'] = error;
  return redact({
    event_id: `event-log-${eventId()}`,
    event_type: 'application_log',
    schema_version: '1.0.0',
    timestamp_utc: now(),
    monotonic_ns: null,
    run_id: context.run_id ?? null,
    episode_id: context.episode_id ?? null,
    step_id: context.step_id ?? null,
    frame_id: context.frame_id ?? null,
    branch_id: context.branch_id ?? null,
    correlation_id: context.correlation_id ?? null,
    source,
    severity,
    provenance: { kind: 'application_log', logger },
    payload,
  }) as Record<string, unknown>;
}

export class StructuredLogger {
  private readonly source: string;
  private readonly logger: string;
  private readonly sink: (jsonLine: string) => void;

  constructor(source: string, logger: string, sink: (jsonLine: string) => void) {
    this.source = source;
    this.logger = logger;
    this.sink = sink;
  }

  write(severity: LogSeverity, message: string, context: LogContext = {}, error?: Error): void {
    const envelope = createLogEnvelope({
      source: this.source,
      logger: this.logger,
      severity,
      message,
      ...context,
      error: error ? { type: error.name, message: error.message } : null,
    });
    this.sink(JSON.stringify(envelope));
  }
}
