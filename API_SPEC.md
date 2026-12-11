# ClaimDesk – API Specification

## 1. Project Overview

ClaimDesk is an employee expense reimbursement application.

Employees can create claims, add expenses, upload receipts and submit claims. Managers review claims, while Finance handles additional approvals and payments.

## 2. User Roles

- EMPLOYEE: Create, edit, upload receipts and submit claims.
- MANAGER: Review, approve or reject claims from their department.
- FINANCE: Review eligible claims and process payments.

## 3. Claim Statuses

- DRAFT
- SUBMITTED
- MANAGER_APPROVED
- MANAGER_REJECTED
- FINANCE_APPROVED
- FINANCE_REJECTED
- RETURNED
- APPROVED
- PAID

Rejected claims are final. 

## 4. API Endpoints

### Authentication
- POST /auth/register
- POST /auth/login

### Claims
- POST /claims – Create a claim.
- GET /claims – Get claims accessible to the logged-in user.
- GET /claims/{claim_id} – Get claim details.
- PUT /claims/{claim_id} – Update a claim.
- POST /claims/{claim_id}/receipts – Upload a receipt (optional `expense_id` form field; defaults to the first expense).
- POST /claims/{claim_id}/submit – Submit a claim.
- POST /claims/{claim_id}/approve – Approve a claim.
- POST /claims/{claim_id}/return – Return a claim for corrections with a reason.
- POST /claims/{claim_id}/reject – Reject a claim.
- POST /claims/{claim_id}/pay – Mark an approved claim as paid.
- PUT /claims/budgets/{department} – Finance sets the current month's budget.

### Notifications
- GET /notifications – Retrieve notifications.
- GET /notifications/stream – Receive notifications through SSE.

### Day 4 web application additions
- GET /claims/budgets — Finance reads all department budgets for the current month.
- PATCH /notifications/{notification_id}/read — Mark the authenticated recipient's notification as read; inaccessible IDs return 404.
- GET /claims accepts repeatable `status` query parameters. Filtering happens before keyset pagination and preserves role/department access checks.
- The Angular application is served at `http://localhost:4200` by Docker Compose. It proxies `/api` to these existing API paths and provides role menus, forms, uploads, review queues, payments, budgets, and authenticated live notifications.

## 5. Business Rules

- Every claim belongs to an employee.
- A claim can contain multiple expense lines.
- Every expense line can contain multiple receipts.
- Claim total is calculated from expense amounts.
- Monetary calculations use Decimal.
- Expense category limits must be validated.
- Expense responses include `expense_id` so uploaded receipts can be attached to a specific expense.
- Duplicate receipts are rejected using content hashes.
- Claims above ₹25,000 require Finance approval after Manager approval.
- Claims of ₹25,000 or below require only Manager approval.
- Employees may self-register. MANAGER and FINANCE registrations require a valid, single-use invitation issued by a trusted operator.
- Manager invitations are bound to a department. Managers can only view and review claims from that department; Finance can review claims across departments.
- Only APPROVED claims can be marked PAID.
- Rejected claims cannot be edited or resubmitted.
- Returned claims can be edited by their employee and resubmitted.
- Return and rejection requests require a non-empty reason, retained with the claim.
- Receipt uploads are capped at 10 MiB and read within that cap.
- Claim lists use keyset pagination: `limit` (1–100) and `after_id`; `X-Next-Cursor` is returned when another page may exist.
- A fully approved claim reserves the department's monthly budget under a row lock; payment moves that amount from reserved to spent.
- Payment retries for an already-paid claim return its existing result without creating another payment.
- Claim, expense, receipt, budget, payment, notification, and outbox data are stored in PostgreSQL.
- Notification events are persisted transactionally and delivered by the outbox worker.
- Users can only access claims permitted by their role and ownership.

## 6. Workflow

DRAFT → SUBMITTED

SUBMITTED → MANAGER_APPROVED / MANAGER_REJECTED

MANAGER_APPROVED → APPROVED 
    (if total <= ₹25,000)

MANAGER_APPROVED → FINANCE_APPROVED / FINANCE_REJECTED
    (if total > ₹25,000)

SUBMITTED / MANAGER_APPROVED → RETURNED
    (reviewer supplies a reason)

RETURNED → SUBMITTED
    (employee corrects and resubmits)

FINANCE_APPROVED → APPROVED

APPROVED → PAID

Rejected statuses are terminal.

## 7. Technical Requirements

- FastAPI for REST APIs.
- Pydantic for request and response validation.
- JWT for authentication.
- Password hashing for credentials.
- Role-based authorization.
- PostgreSQL storage for the current application (the in-memory Day 2 stage is retained in history only).
- SQLAlchemy 2 ORM and Alembic schema migrations.
- `NUMERIC(12,2)` for persisted monetary values.
- Transactional budget reservations, payment idempotency, and a notification outbox.
- Async notification service.
- Server-Sent Events for notification streaming.
- Pytest for automated testing.
- Docker Compose for containerization.

## 8. Acceptance Criteria

- All required claim endpoints work.
- Authentication protects private endpoints.
- Role permissions are enforced.
- Invalid status transitions are rejected.
- Reviewers can return claims for correction or reject them with a reason.
- Expense policies and duplicate receipt validation work.
- Notifications can be retrieved and streamed.
- At least 18 automated tests pass.
- Application runs through Docker Compose.
- AI_NOTES.md documents AI-assisted development.

## 9. PostgreSQL Operations

- Apply schema migrations with `alembic upgrade head`.
- Copy `.env.example` to `.env`, then set unique PostgreSQL and JWT secret values.
- Start PostgreSQL, the API, and the outbox worker with `docker compose up --build -d`.
- Create development manager and finance accounts with `create_test_users.py` using environment-provided credentials; this script refuses to run in production.
- Create a single-use Manager or Finance registration invitation with `python -m scripts.create_role_invitation --role MANAGER --department Data` or `python -m scripts.create_role_invitation --role FINANCE`. The generated code is displayed once and expires after seven days.
- Configure a department's monthly budget through `PUT /claims/budgets/{department}` before approving claims.
- Run `python -m scripts.benchmark_claim_indexes` against PostgreSQL to seed 200,000 temporary claim rows and verify the submitted-claim index with `EXPLAIN ANALYZE`.
- Run `python -m scripts.verify_budget_concurrency` against PostgreSQL to verify that competing approvals cannot overspend a budget.
