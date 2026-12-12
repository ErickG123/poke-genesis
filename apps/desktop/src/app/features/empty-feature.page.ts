import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { ActivatedRoute } from '@angular/router';
import { I18nService } from '../core/services/i18n.service';

@Component({
  selector: 'pg-empty-feature-page',
  template: `
    <section class="page-heading">
      <div>
        <p class="eyebrow">{{ i18n.t('app.subtitle') }}</p>
        <h1>{{ i18n.t(titleKey) }}</h1>
        <p class="muted">{{ i18n.t('feature.emptyBody') }}</p>
      </div>
    </section>
    <section class="empty-state">
      <div class="empty-icon" aria-hidden="true">◇</div>
      <h2>{{ i18n.t('feature.emptyTitle') }}</h2>
      <p>{{ i18n.t('feature.emptyBody') }}</p>
    </section>
  `,
  styles: [
    `
      .page-heading {
        margin-bottom: 1.3rem;
      }
      h1 {
        margin: 0.25rem 0;
        font-size: clamp(1.8rem, 3vw, 2.4rem);
      }
      .eyebrow {
        color: var(--accent);
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.12em;
        text-transform: uppercase;
      }
      .muted {
        color: var(--muted);
      }
      .empty-state {
        display: grid;
        justify-items: center;
        gap: 0.7rem;
        min-height: 19rem;
        align-content: center;
        padding: 2rem;
        border: 1px dashed var(--border-strong);
        border-radius: 1rem;
        text-align: center;
      }
      .empty-state h2,
      .empty-state p {
        margin: 0;
      }
      .empty-state p {
        max-width: 34rem;
        color: var(--muted);
      }
      .empty-icon {
        display: grid;
        place-items: center;
        width: 2.8rem;
        height: 2.8rem;
        border-radius: 0.8rem;
        color: var(--accent);
        background: var(--accent-soft);
        font-size: 1.4rem;
      }
    `,
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class EmptyFeaturePage {
  readonly i18n = inject(I18nService);
  readonly titleKey = String(inject(ActivatedRoute).snapshot.data['titleKey'] ?? 'nav.overview');
}
