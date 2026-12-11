import { HttpClient } from '@angular/common/http';
import { computed, DestroyRef, inject, Injectable, signal } from '@angular/core';
import { Router } from '@angular/router';
import { firstValueFrom } from 'rxjs';
import { Registration, User } from './models';

const TOKEN_KEY = 'claimdesk.access-token';
@Injectable({ providedIn: 'root' })
export class AuthStore {
  private readonly http = inject(HttpClient);
  private readonly router = inject(Router);
  private expiryTimer?: ReturnType<typeof setTimeout>;
  readonly token = signal(sessionStorage.getItem(TOKEN_KEY));
  readonly user = signal<User | null>(null);
  readonly role = computed(() => this.user()?.role);

  constructor() {
    inject(DestroyRef).onDestroy(() => clearTimeout(this.expiryTimer));
  }

  async restore(): Promise<void> {
    if (!this.token()) return;
    try {
      this.user.set(await firstValueFrom(this.http.get<User>('/api/auth/me')));
      this.scheduleExpiry();
    } catch {
      this.clear();
    }
  }

  async login(email: string, password: string): Promise<void> {
    const response = await firstValueFrom(
      this.http.post<{ access_token: string }>('/api/auth/login', { email, password }),
    );
    this.token.set(response.access_token);
    sessionStorage.setItem(TOKEN_KEY, response.access_token);
    try {
      this.user.set(await firstValueFrom(this.http.get<User>('/api/auth/me')));
      this.scheduleExpiry();
    } catch (error) {
      this.clear();
      throw error;
    }
  }
  register(data: Registration) {
    return firstValueFrom(this.http.post<User>('/api/auth/register', data));
  }
  signOut(expired = false) {
    this.clear();
    void this.router.navigate(['/login'], { queryParams: expired ? { expired: '1' } : {} });
  }
  private clear() {
    clearTimeout(this.expiryTimer);
    sessionStorage.removeItem(TOKEN_KEY);
    this.token.set(null);
    this.user.set(null);
  }
  private scheduleExpiry() {
    clearTimeout(this.expiryTimer);
    try {
      const encoded = this.token()!.split('.')[1].replace(/-/g, '+').replace(/_/g, '/');
      const { exp } = JSON.parse(atob(encoded));
      if (typeof exp !== 'number' || !Number.isFinite(exp)) throw new Error('Invalid expiration');
      const delay = exp * 1000 - Date.now();
      if (delay <= 0) {
        this.signOut(true);
        return;
      }
      this.expiryTimer = setTimeout(() => this.signOut(true), Math.min(delay, 2147483647));
    } catch {
      this.signOut(true);
    }
  }
}
