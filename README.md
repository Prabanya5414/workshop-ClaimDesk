# ClaimDesk

Employee expense claims with an Angular web application, FastAPI API,
PostgreSQL database, and notification worker.

## Run with Docker

If `.env` does not already exist, copy `.env.example` to `.env`. Set a database
password and a random `CLAIMDESK_SECRET_KEY` containing at least 32 bytes.

```powershell
docker compose up --build -d
```

- Web application: http://localhost:4200
- Swagger: http://localhost:8000/docs
- Health: http://localhost:8000/health

The frontend sends `/api` requests through its proxy to FastAPI. It does not need
CORS or a browser-visible backend hostname. The proxy also forwards authenticated
SSE streams without buffering. Set `FRONTEND_PORT` or `API_PORT` in `.env` to
change the host ports. The PostgreSQL volume persists across container restarts.

## Create accounts

Choose **Create an account** on the login page to register an Employee. Use the
correct department name; Manager review and budget matching are case-sensitive.

A trusted operator issues invitations for Manager and Finance accounts:

```powershell
docker compose exec api python -m scripts.create_role_invitation --role MANAGER --department General
docker compose exec api python -m scripts.create_role_invitation --role FINANCE
```

Each invited user selects the matching role on the registration page and enters
the generated code. Manager registration must match the invitation's department.
Invitations expire after seven days and work once. All roles then use the same
login page with their registered email and password. There are no default
application credentials. Accounts previously created in local SQLite are separate
from accounts in Docker's PostgreSQL database.

## Day 4 workflow

1. Finance opens **Budgets** and configures the current month's Employee department
   budget. The screen shows available, reserved and spent funds.
2. Employee chooses **New claim**, adds expense lines and saves a draft. The total
   updates immediately, and the form validates category limits and cent precision.
3. On the claim page, Employee can upload a receipt to a selected expense, edit
   the expenses, delete the draft, or submit it.
4. Manager opens **Approval queue** and reviews submitted claims from their
   department. The Manager can approve, request changes, or reject with a reason.
5. For totals above ₹25,000, Finance also approves from their approval queue.
   Final approval reserves funds from the department budget.
6. Finance opens **Payments** and records payment for an approved claim. Payment
   moves the reserved funds into spent funds; it does not perform a bank transfer.
7. Employee sees the PAID status and receives a live update in the notification
   bell. Opening a notification marks it read.

Returned claims can be edited and resubmitted through Manager review. Rejected
claims are final. Current receipt handling retains metadata and duplicate-detection
hashes, not downloadable files. The web interface reflects this limitation.

## Frontend development

Use Node 24 and install dependencies from the lockfile:

```powershell
cd frontend
npm ci
npm start
```

The development server uses http://localhost:4200 and proxies the API to
http://127.0.0.1:8000. Start the backend first. To run the development server while
Docker's frontend is already using port 4200, use `npm start -- --port 4301`.
Set `CLAIMDESK_API_TARGET` to change the API proxy target.

Feature code lives in `frontend/src/app/features`. Injectable Signal stores and
HTTP data access live in `core`; shared UI lives in `shared`; the role-aware shell
lives in `layout`. Routes load feature components lazily. Monetary input is parsed
as integer paise and sent to the API as decimal strings.

## Checks

From the repository root:

```powershell
.venv\Scripts\python.exe -m pytest tests -q
```

From `frontend`:

```powershell
npm run build
npm run lint
npm test
npx playwright install chromium
npm run e2e
```

Vitest covers monetary calculations, access guards, bearer-token handling,
notification parsing, and the claim form. Playwright starts a temporary SQLite API
on port 8800 and an Angular server on port 4300, with isolated test credentials.
It never uses the application's PostgreSQL or local SQLite database. The browser
test server requires the repository's `.venv` and its Python dependencies.

## Installable application

Production builds include a web manifest and Angular service worker. Supported
browsers can install the app from localhost or HTTPS. Only the static application
shell is cached. Authenticated API responses and financial actions are not cached
or queued offline; claim changes require a connection.

Sessions expire **8 hours after login** by default. Set
`CLAIMDESK_ACCESS_TOKEN_EXPIRE_MINUTES` in `.env` to a positive number of minutes
(480 = 8 hours), then recreate the API container to apply a configuration change.
Existing tokens keep their original expiry; sign out and back in for a new token.
Activity does not extend the session automatically.

Sessions are kept in tab-scoped session storage and restored with `/auth/me`.
Expired tokens redirect to login. Signing out clears the browser token and stops
the notification stream. The existing API does not revoke tokens on logout.

## Workshop documentation

- [Day 4 scope and acceptance criteria](docs/DAY4_SPEC.md)
- [API specification](API_SPEC.md)
- [Pre-Day 4 roles and API user guide](docs/ClaimDesk_User_Guide.md)
- [AI assistance and validation notes](AI_NOTES.md)
