import { DestroyRef, Injectable, inject, signal } from '@angular/core';
import { isTauri, invoke } from '@tauri-apps/api/core';
import { listen, UnlistenFn } from '@tauri-apps/api/event';
import { BackendHealth, DesktopLogEntry, SessionStartResult } from '../models/backend.model';

@Injectable({ providedIn: 'root' })
export class BackendService {
  private readonly destroyRef = inject(DestroyRef);
  readonly health = signal<BackendHealth | null>(null);
  readonly logs = signal<DesktopLogEntry[]>([]);
  readonly operationError = signal<string | null>(null);
  readonly lastStart = signal<SessionStartResult | null>(null);
  readonly inTauri = isTauri();
  readonly loading = signal(true);

  private refreshTimer: ReturnType<typeof setInterval> | null = null;
  private unlistenLog: UnlistenFn | null = null;
  private unlistenBackend: UnlistenFn | null = null;

  constructor() {
    if (!this.inTauri) {
      this.loading.set(false);
      return;
    }
    void this.attachEvents();
    void this.refresh();
    this.refreshTimer = globalThis.setInterval(() => void this.refresh(), 5000);
    this.destroyRef.onDestroy(() => {
      if (this.refreshTimer) globalThis.clearInterval(this.refreshTimer);
      this.unlistenLog?.();
      this.unlistenBackend?.();
    });
  }

  async refresh(): Promise<void> {
    if (!this.inTauri) return;
    try {
      const health = await invoke<BackendHealth>('backend_health');
      this.health.set(health);
      this.operationError.set(null);
    } catch (error) {
      this.operationError.set(this.errorMessage(error));
      this.health.set(null);
    } finally {
      this.loading.set(false);
    }
  }

  async startSession(): Promise<void> {
    await this.runOperation(async () => {
      const result = await invoke<SessionStartResult>('session_start');
      this.lastStart.set(result);
      await this.refresh();
    });
  }

  async stopSession(): Promise<void> {
    await this.runOperation(async () => {
      await invoke('session_stop');
      this.lastStart.set(null);
      await this.refresh();
    });
  }

  async pauseSession(): Promise<void> {
    await this.runOperation(async () => {
      await invoke('session_pause');
      await this.refresh();
    });
  }

  async resumeSession(): Promise<void> {
    await this.runOperation(async () => {
      await invoke('session_resume');
      await this.refresh();
    });
  }

  async sendAction(buttonMask: number, holdFrames: number): Promise<void> {
    await this.runOperation(async () => {
      await invoke('session_action', {
        buttonMask,
        holdFrames,
        actionId: `desktop-action-${crypto.randomUUID()}`,
      });
      await this.refresh();
    });
  }

  async cancelBackend(): Promise<void> {
    await this.runOperation(async () => {
      await invoke('backend_cancel');
      await this.refresh();
    });
  }

  private async attachEvents(): Promise<void> {
    try {
      this.unlistenLog = await listen<DesktopLogEntry>('pg-log', ({ payload }) => {
        this.logs.update((entries) => [...entries.slice(-199), payload]);
      });
      this.unlistenBackend = await listen<BackendHealth>('backend-event', ({ payload }) => {
        this.health.set(payload);
      });
    } catch (error) {
      this.operationError.set(this.errorMessage(error));
    }
  }

  private async runOperation(operation: () => Promise<void>): Promise<void> {
    this.operationError.set(null);
    try {
      await operation();
    } catch (error) {
      this.operationError.set(this.errorMessage(error));
    }
  }

  private errorMessage(error: unknown): string {
    return error instanceof Error ? error.message : String(error);
  }
}
