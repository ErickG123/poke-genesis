import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { DecimalPipe, DatePipe } from '@angular/common';
import { I18nService } from '../../core/services/i18n.service';
import type { GenerationEventView, GenerationViewExport } from './generation.model';

const MAX_EXPORT_BYTES = 5 * 1024 * 1024;

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function isGenerationView(value: unknown): value is GenerationViewExport {
  if (!isRecord(value) || value['schema_version'] !== 'pg27-view-v1') return false;
  if (value['access_mode'] !== 'VISION_ONLY' || value['privacy'] !== 'local_file_only_no_upload')
    return false;
  if (!Array.isArray(value['generations']) || value['generations'].length > 5000) return false;
  if (!Array.isArray(value['events']) || value['events'].length > 50_000) return false;
  const generationIds = new Set<string>();
  for (const item of value['generations']) {
    if (!isRecord(item) || typeof item['generation_id'] !== 'string' || !item['generation_id'])
      return false;
    if (generationIds.has(item['generation_id'])) return false;
    generationIds.add(item['generation_id']);
    if (
      item['access_mode'] !== 'VISION_ONLY' ||
      !Array.isArray(item['parent_ids']) ||
      item['parent_ids'].some((parent) => typeof parent !== 'string') ||
      !Array.isArray(item['source_refs']) ||
      !Array.isArray(item['inheritance']) ||
      !Array.isArray(item['inherited_claims'])
    )
      return false;
    for (const source of item['source_refs']) {
      if (
        !isRecord(source) ||
        source['source_kind'] !== 'legacy_agent_knowledge' ||
        typeof source['run_id'] !== 'string' ||
        typeof source['record_id'] !== 'string' ||
        !Number.isInteger(source['version']) ||
        source['namespace'] !== 'agent_knowledge'
      )
        return false;
    }
  }
  for (const item of value['generations']) {
    if (
      !isRecord(item) ||
      (item['parent_ids'] as string[]).some((parent) => !generationIds.has(parent))
    )
      return false;
  }
  for (const item of value['events']) {
    if (
      !isRecord(item) ||
      typeof item['event_type'] !== 'string' ||
      !isRecord(item['payload']) ||
      !Number.isInteger(item['sequence']) ||
      typeof item['created_at_utc'] !== 'string' ||
      typeof item['event_hash'] !== 'string'
    )
      return false;
  }
  return true;
}

@Component({
  selector: 'pg-generations-page',
  imports: [DecimalPipe, DatePipe],
  templateUrl: './generations.page.html',
  styleUrl: './generations.page.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class GenerationsPage {
  readonly i18n = inject(I18nService);
  readonly view = signal<GenerationViewExport | null>(null);
  readonly sourceName = signal('');
  readonly error = signal('');
  readonly generationCount = computed(() => this.view()?.generations.length ?? 0);
  readonly messages = computed(() => this.eventsOf('agent_message'));
  readonly replications = computed(() => this.eventsOf('claim_replication_review'));
  readonly conflicts = computed(() => this.eventsOf('claim_conflict_recorded'));
  readonly outcomes = computed(() => this.eventsOf('generation_outcome'));
  readonly rejected = computed(
    () =>
      this.view()?.generations.flatMap((item) =>
        item.inherited_claims.filter(
          (claim) => claim.decision === 'reject' || claim.status === 'rejected',
        ),
      ) ?? [],
  );

  async loadExport(event: Event): Promise<void> {
    const input = event.target;
    if (!(input instanceof HTMLInputElement)) return;
    const file = input.files?.[0];
    input.value = '';
    this.error.set('');
    if (!file) return;
    if (file.size > MAX_EXPORT_BYTES) {
      this.error.set(this.i18n.t('generations.fileTooLarge'));
      return;
    }
    try {
      const candidate: unknown = JSON.parse(await file.text());
      if (!isGenerationView(candidate)) {
        this.error.set(this.i18n.t('generations.invalidExport'));
        return;
      }
      this.view.set(candidate);
      this.sourceName.set(file.name);
    } catch {
      this.error.set(this.i18n.t('generations.invalidExport'));
    }
  }

  private eventsOf(eventType: string): GenerationEventView[] {
    return (this.view()?.events ?? []).filter((item) => item.event_type === eventType);
  }

  generationStatus(generationId: string, manifestStatus: string): string {
    const outcomes = this.outcomes().filter(
      (event) => event.payload['generation_id'] === generationId,
    );
    const latest = outcomes.at(-1)?.payload['status'];
    return typeof latest === 'string' ? latest : manifestStatus;
  }
}
