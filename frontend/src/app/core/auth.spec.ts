import { TestBed } from '@angular/core/testing';
import { HttpClient, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter, Router, UrlTree } from '@angular/router';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AuthStore } from './auth.store';
import { authInterceptor } from './auth.interceptor';
import { authGuard, roleGuard } from './auth.guard';

describe('sessions and role access', () => {
  let auth: AuthStore;
  let http: HttpTestingController;
  beforeEach(() => {
    sessionStorage.clear();
    TestBed.configureTestingModule({
      providers: [
        provideRouter([]),
        provideHttpClient(withInterceptors([authInterceptor])),
        provideHttpClientTesting(),
      ],
    });
    vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    auth = TestBed.inject(AuthStore);
    http = TestBed.inject(HttpTestingController);
  });
  afterEach(() => {
    http.verify();
    sessionStorage.clear();
  });
  it('loads the account after login and attaches the token to protected API requests', async () => {
    const token = `header.${btoa(JSON.stringify({ exp: Math.floor(Date.now() / 1000) + 1800 }))}.signature`;
    const login = auth.login('employee@example.com', 'Example#2026');
    const request = http.expectOne('/api/auth/login');
    expect(request.request.headers.has('Authorization')).toBe(false);
    request.flush({ access_token: token });
    await Promise.resolve();
    const profile = http.expectOne('/api/auth/me');
    expect(profile.request.headers.get('Authorization')).toBe(`Bearer ${token}`);
    profile.flush({
      user_id: 1,
      name: 'Employee',
      email: 'employee@example.com',
      role: 'EMPLOYEE',
      department: 'General',
    });
    await login;
    expect(auth.role()).toBe('EMPLOYEE');
    expect(sessionStorage.getItem('claimdesk.access-token')).toBe(token);
  });
  it('does not send credentials to third parties', () => {
    auth.token.set('private-token');
    TestBed.inject(HttpClient).get('https://example.com/resource').subscribe();
    const request = http.expectOne('https://example.com/resource');
    expect(request.request.headers.has('Authorization')).toBe(false);
    request.flush({});
  });
  it('clears the session when a protected request is unauthorized', () => {
    auth.token.set('expired-token');
    TestBed.inject(HttpClient)
      .get('/api/claims')
      .subscribe({ error: () => undefined });
    http.expectOne('/api/claims').flush({}, { status: 401, statusText: 'Unauthorized' });
    expect(auth.token()).toBeNull();
    expect(TestBed.inject(Router).navigate).toHaveBeenCalledWith(['/login'], {
      queryParams: { expired: '1' },
    });
  });
  it('redirects unsigned users and prevents employee access to finance routes', () => {
    expect(
      TestBed.runInInjectionContext(() => authGuard({} as never, {} as never)) instanceof UrlTree,
    ).toBe(true);
    auth.user.set({
      user_id: 1,
      name: 'Employee',
      email: 'employee@example.com',
      role: 'EMPLOYEE',
      department: 'General',
    });
    const denied = TestBed.runInInjectionContext(() =>
      roleGuard('FINANCE')({} as never, {} as never),
    );
    expect((denied as UrlTree).toString()).toBe('/claims');
    expect(
      TestBed.runInInjectionContext(() => roleGuard('EMPLOYEE')({} as never, {} as never)),
    ).toBe(true);
  });
  it('removes stored credentials on sign out', () => {
    sessionStorage.setItem('claimdesk.access-token', 'token');
    auth.token.set('token');
    auth.signOut();
    expect(auth.user()).toBeNull();
    expect(auth.token()).toBeNull();
    expect(sessionStorage.getItem('claimdesk.access-token')).toBeNull();
  });
});
