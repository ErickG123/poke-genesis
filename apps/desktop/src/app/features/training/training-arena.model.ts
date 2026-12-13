export interface ParallelWorkerResult {
  worker_id: string;
  attempt: number | null;
  status: string;
  pid?: number;
  error?: string | null;
  result?: {
    steps_done?: number;
    steps_per_second?: number;
    simulated: boolean;
    status: string;
  } | null;
}

export interface ParallelRunView {
  schema_version: 'pg28-v1';
  run_id: string;
  status: string;
  simulated: true;
  mode: 'VISION_ONLY';
  mp_start_method: 'spawn';
  max_workers: number;
  reserved_cpu_units_peak: number;
  reserved_memory_bytes: number;
  reserved_disk_bytes: number;
  duration_seconds: number;
  worker_results: ParallelWorkerResult[];
  resource_snapshot: {
    cpu: { logical_processors: number; utilization_percent: number | null };
    memory: { total_bytes: number | null; available_bytes: number | null; reserved_bytes: number };
    disk: { free_bytes: number; reserved_bytes: number; total_bytes: number };
    gpu: {
      devices: string[];
      utilization_percent: number | null;
      memory_used_bytes: number | null;
      metrics_status: string;
    };
  };
  journal_verification: { valid: true; event_count: number; head_sha256: string };
  worker_journal_verification: Record<
    string,
    { valid: true; event_count: number; head_sha256: string }
  >;
}
