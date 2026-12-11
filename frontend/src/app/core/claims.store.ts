import { computed, inject, Injectable, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { Api, errorMessage } from './api';
import { Claim } from './models';

@Injectable()
export class ClaimsStore {
  private readonly api = inject(Api);
  readonly items = signal<Claim[]>([]);
  readonly loading = signal(false);
  readonly error = signal('');
  readonly cursor = signal<number | undefined>(undefined);
  readonly hasMore = computed(() => this.cursor() !== undefined);
  async load(append = false, statuses: string[] = []) {
    if (this.loading()) return;
    this.loading.set(true);
    this.error.set('');
    try {
      const response = await firstValueFrom(
        this.api.claims(append ? this.cursor() : undefined, statuses),
      );
      this.items.set(append ? [...this.items(), ...(response.body ?? [])] : (response.body ?? []));
      const next = response.headers.get('X-Next-Cursor');
      this.cursor.set(next ? Number(next) : undefined);
    } catch (error) {
      this.error.set(errorMessage(error));
    } finally {
      this.loading.set(false);
    }
  }
}
