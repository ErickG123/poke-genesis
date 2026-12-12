import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { BackendService } from '../../core/services/backend.service';
import { I18nService } from '../../core/services/i18n.service';

@Component({
  selector: 'pg-gameplay-page',
  templateUrl: './gameplay.page.html',
  styleUrl: './gameplay.page.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class GameplayPage {
  readonly backend = inject(BackendService);
  readonly i18n = inject(I18nService);
  readonly holdFrames = signal(8);
  readonly actionPending = signal(false);
  readonly resultMessage = signal<string | null>(null);

  get state(): string {
    return this.backend.health()?.session_state ?? 'STOPPED';
  }

  async start(): Promise<void> {
    this.resultMessage.set(null);
    await this.backend.startSession();
  }

  async stop(): Promise<void> {
    this.resultMessage.set(null);
    await this.backend.stopSession();
  }

  async pause(): Promise<void> {
    await this.backend.pauseSession();
  }

  async resume(): Promise<void> {
    await this.backend.resumeSession();
  }

  async send(mask: number): Promise<void> {
    if (this.actionPending()) return;
    this.actionPending.set(true);
    this.resultMessage.set(null);
    try {
      await this.backend.sendAction(mask, this.holdFrames());
      if (this.backend.operationError()) this.resultMessage.set(this.backend.operationError());
    } finally {
      this.actionPending.set(false);
    }
  }

  async updateHoldFrames(event: Event): Promise<void> {
    const input = event.target as HTMLInputElement;
    const frames = Number(input.value);
    if (Number.isInteger(frames) && frames >= 1 && frames <= 3600) this.holdFrames.set(frames);
  }
}
