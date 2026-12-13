import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { I18nService } from '../../core/services/i18n.service';
import type { ParallelRunView } from './training-arena.model';

const MAX_EXPORT_BYTES = 5 * 1024 * 1024;

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function isParallelRun(value: unknown): value is ParallelRunView {
  if (!isRecord(value) || value['schema_version'] !== 'pg28-v1') return false;
  if (
    value['simulated'] !== true ||
    value['mode'] !== 'VISION_ONLY' ||
    value['mp_start_method'] !== 'spawn'
  )
    return false;
  if (typeof value['run_id'] !== 'string' || !value['run_id'].startsWith('run-pg28-')) return false;
  if (!['completed', 'completed_with_failures'].includes(String(value['status']))) return false;
  if (
    !Number.isInteger(value['max_workers']) ||
    !Array.isArray(value['worker_results']) ||
    value['worker_results'].length > 64
  )
    return false;
  if (
    !isRecord(value['resource_snapshot']) ||
    !isRecord(value['journal_verification']) ||
    value['journal_verification']['valid'] !== true ||
    !isRecord(value['worker_journal_verification'])
  )
    return false;
  if (
    !Number.isInteger(value['journal_verification']['event_count']) ||
    typeof value['journal_verification']['head_sha256'] !== 'string' ||
    !/^[a-f0-9]{64}$/.test(value['journal_verification']['head_sha256'])
  )
    return false;
  const resources = value['resource_snapshot'];
  for (const key of ['cpu', 'memory', 'disk', 'gpu']) if (!isRecord(resources[key])) return false;
  for (const worker of value['worker_results']) {
    if (
      !isRecord(worker) ||
      typeof worker['worker_id'] !== 'string' ||
      typeof worker['status'] !== 'string'
    )
      return false;
    if (
      worker['result'] !== null &&
      worker['result'] !== undefined &&
      (!isRecord(worker['result']) || worker['result']['simulated'] !== true)
    )
      return false;
  }
  for (const journal of Object.values(value['worker_journal_verification'])) {
    if (
      !isRecord(journal) ||
      journal['valid'] !== true ||
      !Number.isInteger(journal['event_count']) ||
      typeof journal['head_sha256'] !== 'string' ||
      !/^[a-f0-9]{64}$/.test(journal['head_sha256'])
    )
      return false;
  }
  return true;
}

@Component({
  selector: 'pg-training-arena-page',
  imports: [DecimalPipe],
  templateUrl: './training-arena.page.html',
  styleUrl: './training-arena.page.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class TrainingArenaPage {
  readonly i18n = inject(I18nService);
  readonly run = signal<ParallelRunView | null>(null);
  readonly sourceName = signal('');
  readonly error = signal('');
  readonly completed = computed(
    () => this.run()?.worker_results.filter((worker) => worker.status === 'completed').length ?? 0,
  );
  readonly failed = computed(
    () => this.run()?.worker_results.filter((worker) => worker.status !== 'completed').length ?? 0,
  );

  async loadRun(event: Event): Promise<void> {
    const input = event.target;
    if (!(input instanceof HTMLInputElement)) return;
    const file = input.files?.[0];
    input.value = '';
    this.error.set('');
    if (!file) return;
    if (file.size > MAX_EXPORT_BYTES) {
      this.error.set(this.i18n.t('training.fileTooLarge'));
      return;
    }
    try {
      const candidate: unknown = JSON.parse(await file.text());
      if (!isParallelRun(candidate)) {
        this.error.set(this.i18n.t('training.invalidRun'));
        return;
      }
      this.run.set(candidate);
      this.sourceName.set(file.name);
    } catch {
      this.error.set(this.i18n.t('training.invalidRun'));
    }
  }
}
