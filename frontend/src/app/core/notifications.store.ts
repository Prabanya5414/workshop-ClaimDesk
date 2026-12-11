import { computed, effect, inject, Injectable, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { Api, errorMessage } from './api';
import { AuthStore } from './auth.store';
import { Notification } from './models';

/** Decode complete SSE frames while preserving a partial frame between chunks. */
export function consumeSse(buffer: string): { events: Notification[]; rest: string } {
  const normalized = buffer.replace(/\r\n/g, '\n');
  const frames = normalized.split('\n\n');
  const rest = frames.pop() ?? '';
  const events: Notification[] = [];
  for (const frame of frames) {
    const data = frame
      .split('\n')
      .filter((line) => line.startsWith('data:'))
      .map((line) => line.slice(5).trimStart())
      .join('\n');
    if (data) {
      try {
        const value = JSON.parse(data);
        if (typeof value.notification_id === 'number' && typeof value.message === 'string')
          events.push(value);
      } catch {
        /* A malformed event must not prevent subsequent notifications. */
      }
    }
  }
  return { events, rest };
}

@Injectable({ providedIn: 'root' })
export class NotificationsStore {
  private readonly api = inject(Api);
  private readonly auth = inject(AuthStore);
  readonly items = signal<Notification[]>([]);
  readonly connected = signal(false);
  readonly error = signal('');
  readonly unread = computed(() => this.items().filter((item) => !item.is_read).length);
  readonly revision = signal(0);
  constructor() {
    effect((onCleanup) => {
      const token = this.auth.token();
      const user = this.auth.user();
      this.items.set([]);
      this.error.set('');
      this.connected.set(false);
      if (!token || !user) return;
      const controller = new AbortController();
      onCleanup(() => controller.abort());
      void this.start(token, controller.signal);
    });
  }
  async markRead(item: Notification) {
    if (item.is_read) return;
    try {
      const updated = await firstValueFrom(this.api.readNotification(item.notification_id));
      this.items.update((items) =>
        items.map((old) => (old.notification_id === updated.notification_id ? updated : old)),
      );
    } catch (error) {
      this.error.set(errorMessage(error));
    }
  }
  private async start(token: string, signal: AbortSignal) {
    let cursor = 0;
    try {
      const items = await firstValueFrom(this.api.notifications());
      if (signal.aborted) return;
      this.items.set(items.sort((a, b) => b.notification_id - a.notification_id));
      cursor = Math.max(0, ...items.map((item) => item.notification_id));
    } catch {
      if (!signal.aborted) this.error.set('Notifications are reconnecting.');
    }
    while (!signal.aborted) {
      try {
        const response = await fetch('/api/notifications/stream', {
          headers: {
            Authorization: `Bearer ${token}`,
            'Last-Event-ID': String(cursor),
            Accept: 'text/event-stream',
          },
          signal,
        });
        if (response.status === 401) {
          this.auth.signOut(true);
          return;
        }
        if (!response.ok || !response.body) throw new Error('Stream unavailable');
        this.connected.set(true);
        this.error.set('');
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';
        try {
          while (!signal.aborted) {
            const { value, done } = await reader.read();
            if (done) break;
            buffer += decoder.decode(value, { stream: true });
            const parsed = consumeSse(buffer);
            buffer = parsed.rest;
            for (const event of parsed.events) {
              if (event.notification_id <= cursor) continue;
              cursor = event.notification_id;
              this.items.update((items) => [event, ...items]);
              this.revision.update((value) => value + 1);
            }
          }
        } finally {
          await reader.cancel().catch(() => undefined);
        }
      } catch {
        if (!signal.aborted) this.error.set('Live updates are reconnecting.');
      }
      if (signal.aborted) return;
      this.connected.set(false);
      await new Promise<void>((resolve) => {
        const done = () => {
          clearTimeout(timer);
          signal.removeEventListener('abort', done);
          resolve();
        };
        const timer = setTimeout(done, 3000);
        signal.addEventListener('abort', done, { once: true });
      });
    }
  }
}
