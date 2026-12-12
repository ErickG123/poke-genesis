import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { BackendService } from '../../core/services/backend.service';
import { I18nService } from '../../core/services/i18n.service';

@Component({
  selector: 'pg-logs-page',
  template: `
    <section class="page-heading">
      <div>
        <p class="eyebrow">{{ i18n.t('app.subtitle') }}</p>
        <h1>{{ i18n.t('logs.title') }}</h1>
        <p class="muted">{{ i18n.t('logs.description') }}</p>
      </div>
    </section>
    @if (backend.logs().length) {
      <ol class="log-list" aria-live="polite">
        @for (entry of backend.logs(); track entry.event_id ?? $index) {
          <li>
            <time>{{ entry.timestamp_utc ?? i18n.t('overview.unknown') }}</time><span
              class="severity"
              [class.error]="entry.severity === 'error'"
              >{{ entry.severity ?? 'info' }}</span
            ><strong>{{ entry.payload?.message ?? entry.message ?? i18n.t('logs.event') }}</strong
            ><code>{{ entry.run_id ?? entry.correlation_id ?? '' }}</code>
          </li>
        }
      </ol>
    } @else {
      <section class="empty-state">
        <h2>{{ i18n.t('logs.emptyTitle') }}</h2>
        <p>{{ i18n.t('logs.emptyBody') }}</p>
      </section>
    }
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
        gap: 0.6rem;
        min-height: 14rem;
        align-content: center;
        justify-items: center;
        border: 1px dashed var(--border-strong);
        border-radius: 1rem;
        text-align: center;
      }
      .empty-state h2,
      .empty-state p {
        margin: 0;
      }
      .empty-state p {
        color: var(--muted);
      }
      .log-list {
        display: grid;
        gap: 0.55rem;
        padding: 0;
        list-style: none;
      }
      .log-list li {
        display: grid;
        grid-template-columns: 12rem 4rem minmax(8rem, 1fr) minmax(5rem, 0.5fr);
        align-items: center;
        gap: 0.65rem;
        padding: 0.8rem;
        border: 1px solid var(--border);
        border-radius: 0.65rem;
        background: var(--surface);
        font-size: 0.76rem;
      }
      .log-list time,
      .log-list code {
        color: var(--muted);
        overflow-wrap: anywhere;
      }
      .severity {
        color: var(--accent);
      }
      .severity.error {
        color: var(--danger);
      }
      @media (max-width: 760px) {
        .log-list li {
          grid-template-columns: 1fr 4rem;
        }
        .log-list strong,
        .log-list code {
          grid-column: 1/-1;
        }
      }
    `,
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class LogsPage {
  readonly backend = inject(BackendService);
  readonly i18n = inject(I18nService);
}
