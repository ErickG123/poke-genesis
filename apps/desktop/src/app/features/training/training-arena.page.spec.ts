import { TestBed } from '@angular/core/testing';
import { TrainingArenaPage } from './training-arena.page';

const runSummary = {
  schema_version: 'pg28-v1',
  run_id: 'run-pg28-smoke-20261213',
  status: 'completed_with_failures',
  simulated: true,
  mode: 'VISION_ONLY',
  mp_start_method: 'spawn',
  max_workers: 2,
  reserved_cpu_units_peak: 2,
  reserved_memory_bytes: 268435456,
  reserved_disk_bytes: 2097152,
  duration_seconds: 0.89,
  worker_results: [
    {
      worker_id: 'worker-alpha',
      attempt: 0,
      status: 'completed',
      pid: 1234,
      error: null,
      result: { status: 'completed', steps_done: 5, steps_per_second: 22.8, simulated: true },
    },
    {
      worker_id: 'worker-bravo',
      attempt: 1,
      status: 'failed',
      pid: 2345,
      error: 'synthetic failure',
      result: null,
    },
  ],
  resource_snapshot: {
    cpu: { logical_processors: 12, utilization_percent: null },
    memory: { total_bytes: 16000000000, available_bytes: 8000000000, reserved_bytes: 0 },
    disk: { free_bytes: 30000000000, reserved_bytes: 0, total_bytes: 40000000000 },
    gpu: {
      devices: ['AMD Radeon RX 6600'],
      utilization_percent: null,
      memory_used_bytes: null,
      metrics_status: 'unavailable',
    },
  },
  journal_verification: { valid: true, event_count: 27, head_sha256: 'a'.repeat(64) },
  worker_journal_verification: {
    'workers/worker-alpha/events.jsonl': {
      valid: true,
      event_count: 8,
      head_sha256: 'b'.repeat(64),
    },
  },
};

async function importJson(component: TrainingArenaPage, value: unknown): Promise<void> {
  const input = document.createElement('input');
  const file = new File([JSON.stringify(value)], 'run-summary.json', { type: 'application/json' });
  Object.defineProperty(file, 'text', { value: async () => JSON.stringify(value) });
  Object.defineProperty(input, 'files', { value: [file] });
  await component.loadRun({ target: input } as unknown as Event);
}

describe('TrainingArenaPage', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({ imports: [TrainingArenaPage] }).compileComponents();
  });

  it('imports an integrity-checked synthetic report and displays resource reservations', async () => {
    const fixture = TestBed.createComponent(TrainingArenaPage);
    await importJson(fixture.componentInstance, runSummary);
    fixture.detectChanges();
    expect(fixture.componentInstance.completed()).toBe(1);
    expect(fixture.componentInstance.failed()).toBe(1);
    expect(fixture.nativeElement.textContent).toContain('AMD Radeon RX 6600');
    expect(fixture.nativeElement.textContent).toContain('synthetic');
    fixture.destroy();
  });

  it('rejects a report that claims real work or has a broken journal', async () => {
    const fixture = TestBed.createComponent(TrainingArenaPage);
    await importJson(fixture.componentInstance, { ...runSummary, simulated: false });
    expect(fixture.componentInstance.run()).toBeNull();
    await importJson(fixture.componentInstance, {
      ...runSummary,
      journal_verification: { ...runSummary.journal_verification, valid: false },
    });
    expect(fixture.componentInstance.run()).toBeNull();
    expect(fixture.componentInstance.error()).not.toBe('');
    fixture.destroy();
  });
});
