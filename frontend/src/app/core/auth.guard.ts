import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { AuthStore } from './auth.store';
import { Role } from './models';

export const authGuard: CanActivateFn = () =>
  inject(AuthStore).user() ? true : inject(Router).createUrlTree(['/login']);
export function roleGuard(...roles: Role[]): CanActivateFn {
  return () =>
    roles.includes(inject(AuthStore).role()!) ? true : inject(Router).createUrlTree(['/claims']);
}
