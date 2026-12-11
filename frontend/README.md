# ClaimDesk frontend

Angular 21 with standalone components, lazy routes, Reactive Forms, Material,
Signal stores, HttpClient, and authenticated SSE.

## Development

Use Node 24. From this directory:

```text
npm ci
npm start
```

The web application runs on port 4200 and proxies `/api` to port 8000. The backend
must already be running. Use `npm start -- --port 4301` if Docker occupies port
4200; set `CLAIMDESK_API_TARGET` to change the backend target.

## Checks

```text
npm run build
npm run lint
npm test
npx playwright install chromium
npm run e2e
```

Browser tests launch their own API on port 8800, their own frontend on port 4300,
and a temporary SQLite database. They require the repository's Python `.venv`.
The isolated test accounts are defined only in `e2e/server.py` and do not exist
in the real application.

## Structure

- `src/app/core`: account, claims and notification stores; API and money helpers.
- `src/app/features`: authentication, claim lists/forms/details, and budgets.
- `src/app/layout`: responsive role-aware application shell and notification bell.
- `src/app/shared`: reusable icons, statuses and review/confirmation dialogs.
- `e2e`: Playwright scenarios and isolated backend runner.

See the [project README](../README.md) for Docker and account setup, and the
[Day 4 specification](../docs/DAY4_SPEC.md) for scope and acceptance criteria.
