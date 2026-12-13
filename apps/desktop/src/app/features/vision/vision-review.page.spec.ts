import { TestBed } from '@angular/core/testing';
import { vi } from 'vitest';
import { VisionReviewPage } from './vision-review.page';

describe('VisionReviewPage', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({ imports: [VisionReviewPage] }).compileComponents();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('imports an explicitly selected local queue and preserves original OCR text', async () => {
    const fixture = TestBed.createComponent(VisionReviewPage);
    const component = fixture.componentInstance;
    const file = {
      name: 'local-review-queue.json',
      size: 100,
      text: async () =>
        JSON.stringify({
          schema_version: '1.0.0',
          items: [
            {
              intervention_id: 'review-001',
              candidate: {
                frame_id: 'frame-001',
                raw_text: 'POKEM0N',
                normalized_text: 'POKEM0N',
                state: 'unknown',
                confidence: 0.5,
              },
            },
          ],
        }),
    };
    const input = { files: [file], value: 'local-review-queue.json' };
    await component.loadQueue({ target: input } as unknown as Event);

    expect(component.candidates()).toHaveLength(1);
    expect(component.candidates()[0].rawText).toBe('POKEM0N');
    expect(component.candidates()[0].correctedText).toBe('POKEM0N');
    expect(component.candidates()[0].reviewed).toBe(false);
    expect(component.sourceFile()).toBe('local-review-queue.json');
    fixture.destroy();
  });

  it('exports only reviewed corrections as human interventions', async () => {
    const createObjectURL = vi.fn(() => 'blob:local-review');
    const revokeObjectURL = vi.fn();
    vi.stubGlobal('URL', { createObjectURL, revokeObjectURL });
    const click = vi
      .spyOn(HTMLAnchorElement.prototype, 'click')
      .mockImplementation(() => undefined);
    const fixture = TestBed.createComponent(VisionReviewPage);
    const component = fixture.componentInstance;
    const file = {
      name: 'local-review-queue.json',
      size: 100,
      text: async () =>
        JSON.stringify({
          schema_version: '1.0.0',
          items: [
            {
              intervention_id: 'review-002',
              candidate: { frame_id: 'frame-002', normalized_text: 'POKEM0N', state: 'dialogue' },
            },
          ],
        }),
    };
    await component.loadQueue({ target: { files: [file], value: '' } } as unknown as Event);
    component.candidates.update((items) =>
      items.map((item) => ({ ...item, correctedText: 'POKEMON' })),
    );
    component.reviewer.set('reviewer-local');
    component.markReviewed(component.candidates()[0]);
    component.exportReviews();

    expect(createObjectURL).toHaveBeenCalledOnce();
    expect(click).toHaveBeenCalledOnce();
    expect(component.error()).toBe('');
    fixture.destroy();
  });
});
