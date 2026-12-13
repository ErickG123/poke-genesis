export type SessionState = 'STOPPED' | 'WAITING_FOR_SCRIPT' | 'RUNNING' | 'PAUSED' | 'FAILED';
export type EmulatorState = 'DISCONNECTED' | 'CONNECTING' | 'CONNECTED';

export interface BackendHealth {
  backend: string;
  backend_status: 'healthy' | 'stopping';
  protocol_version: string;
  python_version: string;
  session_state: SessionState;
  session_id: string | null;
  run_id: string | null;
  emulator_state: EmulatorState;
  simulated: boolean | null;
  error_type: string | null;
}

export interface SessionStartResult {
  status: 'WAITING_FOR_SCRIPT' | 'RUNNING';
  run_id: string;
  session_id: string | null;
  script_path: string | null;
  instructions?: string;
  simulated: boolean | null;
}

export interface DesktopLogEntry {
  event_id?: string;
  timestamp_utc?: string;
  severity?: string;
  source?: string;
  run_id?: string | null;
  episode_id?: string | null;
  correlation_id?: string | null;
  message?: string;
  payload?: { message?: string; error?: { type?: string; message?: string } };
}
