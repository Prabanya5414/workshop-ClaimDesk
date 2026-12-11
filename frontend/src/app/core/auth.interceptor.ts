import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { catchError, throwError } from 'rxjs';
import { AuthStore } from './auth.store';

export const authInterceptor: HttpInterceptorFn = (request, next) => {
  const auth = inject(AuthStore);
  // Never attach credentials to assets, absolute URLs, or third-party requests.
  const protectedRequest =
    request.url.startsWith('/api/') &&
    !['/api/auth/login', '/api/auth/register'].includes(request.url);
  const token = auth.token();
  const outgoing =
    protectedRequest && token
      ? request.clone({ setHeaders: { Authorization: `Bearer ${token}` } })
      : request;
  return next(outgoing).pipe(
    catchError((error: unknown) => {
      if (protectedRequest && error instanceof HttpErrorResponse && error.status === 401)
        auth.signOut(true);
      return throwError(() => error);
    }),
  );
};
