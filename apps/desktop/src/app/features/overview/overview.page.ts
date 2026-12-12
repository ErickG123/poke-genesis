import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { BackendService } from '../../core/services/backend.service';
import { I18nService } from '../../core/services/i18n.service';
import { RouterLink } from '@angular/router';
import { IconComponent } from '../../shared/icon/icon.component';

@Component({
  selector: 'pg-overview-page',
  imports: [IconComponent, RouterLink],
  templateUrl: './overview.page.html',
  styleUrl: './overview.page.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class OverviewPage {
  readonly backend = inject(BackendService);
  readonly i18n = inject(I18nService);

  status(key: string): string {
    return this.i18n.t(key);
  }
}
