import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { OnDestroy } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { I18nService } from '../../core/services/i18n.service';

interface ReviewCandidate {
  interventionId: string;
  frameId: string;
  rawText: string;
  state: string;
  confidence: number | null;
  correctedText: string;
  correctedState: string;
  evidenceRef: string;
  reviewed: boolean;
  previewUrl: string | null;
}

const SCREEN_STATES = [
  'boot_title',
  'overworld',
  'dialogue',
  'menu',
  'party',
  'bag',
  'pokedex',
  'battle',
  'move_selection',
  'transition',
  'fade',
  'unknown',
] as const;

@Component({
  selector: 'pg-vision-review-page',
  imports: [FormsModule, DecimalPipe],
  templateUrl: './vision-review.page.html',
  styleUrl: './vision-review.page.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class VisionReviewPage implements OnDestroy {
  readonly i18n = inject(I18nService);
  readonly screenStates = SCREEN_STATES;
  readonly candidates = signal<ReviewCandidate[]>([]);
  readonly reviewer = signal('');
  readonly error = signal('');
  readonly sourceFile = signal('');

  ngOnDestroy(): void {
    for (const candidate of this.candidates()) {
      if (candidate.previewUrl) URL.revokeObjectURL(candidate.previewUrl);
    }
  }

  async loadQueue(event: Event): Promise<void> {
    this.error.set('');
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;
    if (file.size > 5 * 1024 * 1024) {
      this.error.set(this.i18n.t('vision.fileTooLarge'));
      input.value = '';
      return;
    }
    try {
      const parsed: unknown = JSON.parse(await file.text());
      if (!this.isReviewQueue(parsed)) throw new Error(this.i18n.t('vision.invalidQueue'));
      const rows = parsed.items.map((item) => this.toReviewCandidate(item));
      this.candidates.set(rows);
      this.sourceFile.set(file.name);
    } catch (error) {
      this.candidates.set([]);
      this.error.set(error instanceof Error ? error.message : this.i18n.t('vision.invalidQueue'));
    } finally {
      input.value = '';
    }
  }

  markReviewed(candidate: ReviewCandidate): void {
    this.candidates.update((items) =>
      items.map((item) =>
        item.interventionId === candidate.interventionId ? { ...item, reviewed: true } : item,
      ),
    );
  }

  async attachPreview(event: Event, candidate: ReviewCandidate): Promise<void> {
    this.error.set('');
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;
    if (file.type !== 'image/png' || file.size > 8 * 1024 * 1024) {
      this.error.set(this.i18n.t('vision.invalidImage'));
      input.value = '';
      return;
    }
    const url = URL.createObjectURL(file);
    this.candidates.update((items) =>
      items.map((item) => {
        if (item.interventionId !== candidate.interventionId) return item;
        if (item.previewUrl) URL.revokeObjectURL(item.previewUrl);
        return { ...item, previewUrl: url };
      }),
    );
    input.value = '';
  }

  exportReviews(): void {
    const reviewer = this.reviewer().trim();
    const reviewed = this.candidates().filter((candidate) => candidate.reviewed);
    if (!reviewer || reviewed.length === 0) {
      this.error.set(this.i18n.t('vision.reviewRequired'));
      return;
    }
    const output = {
      schema_version: '1.0.0',
      origin: 'human_intervention',
      reviewer,
      created_at_utc: new Date().toISOString(),
      source_file_name: this.sourceFile(),
      reviews: reviewed.map((candidate, index) => ({
        intervention_id: candidate.interventionId,
        version: 1,
        frame_id: candidate.frameId,
        corrected_text: candidate.correctedText,
        corrected_state: candidate.correctedState,
        evidence_refs: [candidate.evidenceRef],
        review_index: index + 1,
      })),
      note: 'Human correction is an intervention; it does not change the OCR candidate or establish a discovered fact.',
    };
    const blob = new Blob([JSON.stringify(output, null, 2)], { type: 'application/json' });
    const objectUrl = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = objectUrl;
    anchor.download = 'pg10-human-reviews.json';
    anchor.click();
    URL.revokeObjectURL(objectUrl);
    this.error.set('');
  }

  private isReviewQueue(value: unknown): value is { schema_version: string; items: unknown[] } {
    if (!value || typeof value !== 'object') return false;
    const queue = value as { schema_version?: unknown; items?: unknown };
    return (
      queue.schema_version === '1.0.0' && Array.isArray(queue.items) && queue.items.length <= 10_000
    );
  }

  private toReviewCandidate(value: unknown): ReviewCandidate {
    if (!value || typeof value !== 'object') throw new Error(this.i18n.t('vision.invalidQueue'));
    const item = value as { intervention_id?: unknown; candidate?: unknown };
    const candidate = item.candidate as Record<string, unknown> | undefined;
    if (
      typeof item.intervention_id !== 'string' ||
      !/^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$/.test(item.intervention_id) ||
      !candidate ||
      typeof candidate['frame_id'] !== 'string'
    ) {
      throw new Error(this.i18n.t('vision.invalidQueue'));
    }
    if (!/^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$/.test(candidate['frame_id'])) {
      throw new Error(this.i18n.t('vision.invalidQueue'));
    }
    const rawText =
      typeof candidate['raw_text'] === 'string'
        ? candidate['raw_text']
        : typeof candidate['text'] === 'string'
          ? candidate['text']
          : '';
    const correctedText =
      typeof candidate['normalized_text'] === 'string' ? candidate['normalized_text'] : rawText;
    const state =
      typeof candidate['state'] === 'string' &&
      SCREEN_STATES.includes(candidate['state'] as (typeof SCREEN_STATES)[number])
        ? candidate['state']
        : 'unknown';
    return {
      interventionId: item.intervention_id,
      frameId: candidate['frame_id'],
      rawText,
      state,
      confidence: typeof candidate['confidence'] === 'number' ? candidate['confidence'] : null,
      correctedText,
      correctedState: state,
      evidenceRef: candidate['frame_id'],
      reviewed: false,
      previewUrl: null,
    };
  }
}
