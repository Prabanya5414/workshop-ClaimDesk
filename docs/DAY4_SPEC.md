# Day 4 — ClaimDesk web application

Source: *Workshop Plan - ClaimsTracker.pdf*, page 4, Capstone 4.

## Scope

Build an Angular application on the existing FastAPI/PostgreSQL application. The
workshop requires login and a role-based menu, expense lines and a live total,
receipt uploads with progress, Manager and Finance review queues, payments and
budgets, a notification bell, Vitest tests, and Playwright tests demonstrating a
claim from draft to paid. Use standalone components, lazy routing, Reactive Forms,
HttpClient/interceptors, RxJS, Signals, Angular Material, and responsive layouts.

## Acceptance criteria

1. Users can register (with an invitation for privileged roles), log in, refresh
   their session from `/auth/me`, and sign out. Expired sessions return to login.
2. Employees see their claims and can create, edit, delete drafts, submit, and
   correct returned claims. Menus and route guards respect the user's role; the
   existing API remains the authority for permissions.
3. Expense forms validate category limits and cent precision. Live totals use
   integer paise, and API requests serialize money as decimal strings.
4. Receipts attach to a chosen expense and show real upload progress, success,
   duplicate-file errors, and the 10 MiB limit. The interface accurately explains
   the existing metadata-only receipt implementation.
5. Managers see submitted claims in their department. Finance sees claims awaiting
   Finance approval. Both can approve, return, or reject with a required reason
   for return/rejection. Invalid actions are unavailable in the interface.
6. Finance sees approved and paid claims, records payments, and reads/updates the
   current month's department budgets with available, reserved, and spent totals.
7. All roles have a notification bell backed by authenticated SSE, reconnecting
   with an event cursor and cancelling streams on sign-out. Notifications can be
   marked as read by their recipient.
8. Loading, empty, validation, and API error states are accessible. Navigation and
   forms work on desktop and mobile and with a keyboard.
9. Vitest tests exercise money validation, session/access behavior and components.
   Playwright exercises the real frontend and an isolated test API, including a
   claim's draft-to-paid lifecycle across roles. Existing pytest tests still pass.
10. `docker compose up --build -d` starts PostgreSQL, API, worker, and frontend.
    The frontend proxies `/api` and SSE to FastAPI. Existing Swagger remains at
    port 8000; the frontend is served at port 4200 by default.

## Necessary API additions

- Read the current month's department budgets (Finance only).
- Mark a notification as read (recipient only).
- Filter claims by repeatable status values before pagination, preserving existing
  access checks so queues include eligible claims across large histories.
- Flush an initial SSE comment immediately so idle connections are established
  promptly through frontend proxies.

Preserve existing authentication, department restrictions, expense policies,
approval thresholds, payment idempotency, and budget reservation behavior.

## PWA and scope boundaries

Provide an installable application shell with a manifest and service worker.
Do not cache authenticated API responses or queue financial actions offline.
Receipt storage/downloads, bank transfers, email delivery, password reset, and
user administration remain outside this Day 4 capstone.

## Implementation decisions

- Angular 21 supports the installed Node 24.11 runtime; use a locked dependency
  tree and Node 24 for Docker builds.
- Signal-based injectable stores handle authenticated user, claims, and
  notifications. Feature components consume a separate data-access layer.
- Keep bearer tokens in session storage for the current browser tab. Use an
  authenticated fetch stream for SSE because native EventSource cannot attach an
  Authorization header. Use XHR-backed HttpClient for real upload progress.
- Browser tests use their own temporary database and test accounts, never the
  user's Docker database. No real user credentials are added to the application.

Framework references: [Angular compatibility](https://angular.dev/reference/versions),
[HTTP setup](https://angular.dev/guide/http/setup),
[Angular testing](https://angular.dev/guide/testing).

## Verification completed

- 46 pytest tests, 20 Vitest tests, and 3 Playwright scenarios pass.
- The browser scenarios verify both-approval draft-to-paid flow, receipt upload,
  budget updates, payment notifications, role restrictions, mobile layout, and
  correction/rejection behavior against an isolated API.
- ESLint and the production Angular build pass. Docker Compose builds and starts
  the frontend alongside the existing API, database and notification worker.
- The application and its proxied health endpoint respond at port 4200.
