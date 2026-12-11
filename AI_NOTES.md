# AI Notes – ClaimDesk

## 1. Project Overview
ClaimDesk is a FastAPI-based employee expense claim management application.

It supports:
- Employee claim creation and editing.
- Receipt uploads and duplicate receipt detection.
- Manager and Finance approval workflows.
- JWT-based authentication and role-based authorization.
- Notifications and Server-Sent Events (SSE).

## 2. AI Assistance
ChatGPT was used as a learning and development assistant during implementation.

AI assistance included:
- Explaining FastAPI concepts and project architecture.
- Understanding Pydantic validation and API schemas.
- Learning JWT authentication and password hashing.
- Debugging API and pytest errors.
- Understanding Dockerfiles and Docker Compose.
- Reviewing implementation steps and explaining technical decisions.

All generated suggestions were reviewed and tested during development.

## 3. Important Technical Decisions
- Used FastAPI to develop REST API endpoints.
- Used Pydantic for request validation and response schemas.
- Used JWT for authentication.
- Used role-based access control for Employee, Manager, and Finance roles.
- Used receipt hashing to identify duplicate uploads.
- Used Server-Sent Events for notification streaming.
- Added a reasoned return-for-correction workflow, separate from final rejection.
- Kept claim totals derived from Decimal expense lines and validated cent precision.
- Limited uploaded receipt reads to 10 MiB.
- Used pytest and HTTPX for API testing.
- Used Docker and Docker Compose to containerize and run the API.
- Migrated in-memory application storage to PostgreSQL using SQLAlchemy 2 and Alembic.
- Added PostgreSQL constraints, query indexes, keyset claim pagination, and `NUMERIC(12,2)` persistence.
- Added row-locked monthly budget reservation, idempotent payment records, and a transactional notification outbox worker.
- Added scripts for 200,000-row `EXPLAIN ANALYZE` validation and concurrent budget-lock verification.

## 4. Testing
The application test suite was executed using:

`uv run pytest`

Day 3 verified result: **34 tests passed**.

The full suite also passed against the disposable PostgreSQL Compose database.
PostgreSQL validation confirmed the Alembic schema matches the ORM, the API
health check succeeds, the 200,000-row benchmark uses the submitted-claims
partial index, and competing reservations cannot overspend the test budget.
The PostgreSQL run passed 33 tests before the final receipt-preservation test
was added; the complete 34-test suite passes on the SQLite test database.

## 5. Docker
- Created a Dockerfile to build the ClaimDesk API image.
- Created a `.dockerignore` file.
- Created `docker-compose.yml` for PostgreSQL, the API, and the outbox worker.
- Verified the application health endpoint against PostgreSQL.

## 6. Current Limitations
- Day 3 PostgreSQL integration and concurrency/performance scripts require a running PostgreSQL service.
- The notification sender is a local demonstration implementation; replace it with a production delivery provider when deploying.

## 7. Day 4 — Angular web application

The Day 4 scope was taken from page 4 of `Workshop Plan - ClaimsTracker.pdf` and
recorded in `docs/DAY4_SPEC.md` before implementation. Added the Angular frontend
with standalone, lazy-loaded features, Reactive Forms, Material controls,
HttpClient/interceptors, RxJS, and Signal-based stores. The app includes account
registration/login, role menus, claims and corrections, receipt upload progress,
review dialogs, payments, monthly budgets, and an authenticated SSE notification
bell. Production builds include an installable shell; API responses are not
cached and financial operations are not queued offline.

Added Finance-only budget reads, recipient-only notification read updates, and
status-filtered claim lists. Existing approval and budget reservation rules are
preserved. Docker Compose now starts an nginx frontend on port 4200 with an API
and SSE proxy; Swagger remains at port 8000.

AI-generated code required corrections during validation:

- The first HTTP setup referenced `withXhr`, an API in newer Angular documentation
  that is absent from Angular 21. The installed Angular 21 source confirms XHR is
  already the default, so the unsupported provider was removed.
- Browser tests caught delayed establishment of idle SSE streams through the
  proxy. Sending an initial SSE comment flushes the response immediately.
- A mobile layout test found that an absolutely positioned hidden table label
  extended the document width. Giving the horizontal table container a positioning
  context contains the label while retaining accessible column text.
- The browser test command containing a `|` pattern was misinterpreted by the
  Windows npm wrapper. Focused checks were run through Playwright's Node entry
  point; the normal `npm run e2e` command works without special quoting.

Frontend component/unit checks use Vitest; browser checks use Playwright with a
temporary SQLite API and separate test accounts. Browser tests do not seed or
mutate the user's Docker database. The frontend was also opened against the
Docker proxy in a headless browser, with no page errors on the login screen.

Day 4 verification on 10 December 2026:

- Python API/domain suite: **46 passed** (isolated SQLite).
- Vitest unit/component suite: **20 passed**.
- Playwright browser suite: **3 passed**: draft-to-paid through both approval
  roles and live notifications; mobile navigation and access restrictions;
  return/correction/resubmission and final rejection.
- ESLint: passed. Production Angular build: passed locally and in Docker.
- Docker frontend, API proxy, and PostgreSQL health checks: passed.

The existing FastAPI TestClient emits an HTTPX deprecation warning. PostgreSQL
load/concurrency benchmarks were not repeated for these frontend additions.

## 8. Session duration

At the user's request, changed login sessions to 8 hours (480 minutes), configurable
through `CLAIMDESK_ACCESS_TOKEN_EXPIRE_MINUTES`. The API validates that the value is
a positive integer, and Docker Compose passes it to the API container. The Angular
logout timer already uses the issued token's expiry. Existing tokens retain their
original expiry until the user signs in again.

Validation: all 9 authentication/security tests passed; additional process-level
checks verified the default, an override, rejection of invalid settings, and an
issued token's eight-hour expiry. Updated the environment example, README, and
Markdown/Word user guides.
