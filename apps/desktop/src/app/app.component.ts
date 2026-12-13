import { ChangeDetectionStrategy, Component, HostListener, inject } from '@angular/core';
import { Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { BackendService } from './core/services/backend.service';
import { I18nService } from './core/services/i18n.service';
import { PreferencesService } from './core/services/preferences.service';

@Component({
  selector: 'pg-root',
  imports: [RouterLink, RouterLinkActive, RouterOutlet],
  templateUrl: './app.component.html',
  styleUrl: './app.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class App {
  readonly backend = inject(BackendService);
  private readonly router = inject(Router);
  readonly i18n = inject(I18nService);
  readonly preferences = inject(PreferencesService);
  readonly version = '0.1.0';
  readonly navigation = [
    { path: '/overview', label: 'nav.overview', glyph: '⌂' },
    { path: '/gameplay', label: 'nav.gameplay', glyph: '◎' },
    { path: '/vision', label: 'nav.vision', glyph: '◉' },
    { path: '/atlas', label: 'nav.atlas', glyph: '▦' },
    { path: '/knowledge', label: 'nav.knowledge', glyph: '◇' },
    { path: '/experiments', label: 'nav.experiments', glyph: '⌁' },
    { path: '/training', label: 'nav.training', glyph: '↗' },
    { path: '/replays', label: 'nav.replays', glyph: '▷' },
    { path: '/logs', label: 'nav.logs', glyph: '≡' },
    { path: '/settings', label: 'nav.settings', glyph: '⚙' },
    { path: '/documentation', label: 'nav.documentation', glyph: '▤' },
  ];

  @HostListener('window:keydown', ['$event'])
  onShortcut(event: KeyboardEvent): void {
    const target = event.target;
    if (
      !event.ctrlKey ||
      !event.shiftKey ||
      event.altKey ||
      event.metaKey ||
      !/^\d$/.test(event.key)
    )
      return;
    if (
      target instanceof HTMLElement &&
      (target.isContentEditable || ['INPUT', 'SELECT', 'TEXTAREA'].includes(target.tagName))
    )
      return;
    const index = event.key === '0' ? 9 : Number(event.key) - 1;
    const route = this.navigation[index]?.path;
    if (!route) return;
    event.preventDefault();
    void this.router.navigateByUrl(route);
  }
}
