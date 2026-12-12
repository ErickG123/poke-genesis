import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { I18nService } from '../../core/services/i18n.service';
import { PreferencesService } from '../../core/services/preferences.service';

@Component({
  selector: 'pg-settings-page',
  template: `
    <section class="page-heading">
      <div>
        <p class="eyebrow">{{ i18n.t('app.subtitle') }}</p>
        <h1>{{ i18n.t('settings.title') }}</h1>
        <p class="muted">{{ i18n.t('settings.description') }}</p>
      </div>
    </section>
    <section class="settings-card">
      <label for="language">{{ i18n.t('settings.language') }}</label><select
        id="language"
        [value]="i18n.language()"
        (change)="setLanguage($event)"
      >
        <option value="pt-BR">Português (Brasil)</option>
        <option value="en">English</option>
      </select>
      <span class="setting-label">{{ i18n.t('settings.theme') }}</span>
      <div class="theme-options">
        <button
          type="button"
          [attr.aria-pressed]="preferences.theme() === 'dark'"
          (click)="preferences.setTheme('dark')"
        >
          {{ i18n.t('settings.dark') }}</button><button
          type="button"
          [attr.aria-pressed]="preferences.theme() === 'light'"
          (click)="preferences.setTheme('light')"
        >
          {{ i18n.t('settings.light') }}
        </button>
      </div>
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
      .settings-card {
        display: grid;
        grid-template-columns: minmax(10rem, 1fr) minmax(12rem, 2fr);
        align-items: center;
        gap: 1rem;
        max-width: 42rem;
        padding: 1.25rem;
        border: 1px solid var(--border);
        border-radius: 1rem;
        background: var(--surface);
      }
      label,
      .setting-label {
        font-size: 0.82rem;
        font-weight: 650;
      }
      select,
      .theme-options button {
        min-height: 2.5rem;
        padding: 0.55rem 0.7rem;
        border: 1px solid var(--border-strong);
        border-radius: 0.55rem;
        color: var(--text);
        background: var(--surface-raised);
        font: inherit;
      }
      .theme-options {
        display: flex;
        gap: 0.5rem;
      }
      .theme-options button {
        cursor: pointer;
      }
      .theme-options button[aria-pressed='true'] {
        border-color: var(--accent);
        box-shadow: 0 0 0 1px var(--accent);
      }
      @media (max-width: 560px) {
        .settings-card {
          grid-template-columns: 1fr;
        }
      }
    `,
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class SettingsPage {
  readonly i18n = inject(I18nService);
  readonly preferences = inject(PreferencesService);
  setLanguage(event: Event): void {
    this.i18n.setLanguage((event.target as HTMLSelectElement).value === 'en' ? 'en' : 'pt-BR');
  }
}
