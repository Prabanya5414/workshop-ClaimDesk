# ClaimDesk – API Specification

## 1. Project Overview

ClaimDesk is an employee expense reimbursement application.

Employees can create claims, add expenses, upload receipts and submit claims. Managers review claims, while Finance handles additional approvals and payments.

## 2. User Roles

- EMPLOYEE: Create, edit, upload receipts and submit claims.
- MANAGER: Review, approve reject claims.
- FINANCE: Review eligible claims and process payments.

## 3. Claim Statuses

- DRAFT
- SUBMITTED
- MANAGER_APPROVED
- MANAGER_REJECTED
- FINANCE_APPROVED
- FINANCE_REJECTED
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
- POST /claims/{claim_id}/receipts – Upload a receipt.
- POST /claims/{claim_id}/submit – Submit a claim.
- POST /claims/{claim_id}/approve – Approve a claim.
- POST /claims/{claim_id}/reject – Reject a claim.
- POST /claims/{claim_id}/pay – Mark an approved claim as paid.

### Notifications
- GET /notifications – Retrieve notifications.
- GET /notifications/stream – Receive notifications through SSE.

## 5. Business Rules

- Every claim belongs to an employee.
- A claim can contain multiple expense lines.
- Every expense line can contain multiple receipts.
- Claim total is calculated from expense amounts.
- Monetary calculations use Decimal.
- Expense category limits must be validated.
- Duplicate receipts are rejected using content hashes.
- Claims above ₹25,000 require Finance approval after Manager approval.
- Claims of ₹25,000 or below require only Manager approval.
- Only APPROVED claims can be marked PAID.
- Rejected claims cannot be edited or resubmitted.
- Users can only access claims permitted by their role and ownership.

## 6. Workflow

DRAFT → SUBMITTED

SUBMITTED → MANAGER_APPROVED / MANAGER_REJECTED

MANAGER_APPROVED → APPROVED 
    (if total <= ₹25,000)

MANAGER_APPROVED → FINANCE_APPROVED / FINANCE_REJECTED
    (if total > ₹25,000)

FINANCE_APPROVED → APPROVED

APPROVED → PAID

Rejected statuses are terminal.

## 7. Technical Requirements

- FastAPI for REST APIs.
- Pydantic for request and response validation.
- JWT for authentication.
- Password hashing for credentials.
- Role-based authorization.
- In-memory storage for Day 2.
- Async notification service.
- Server-Sent Events for notification streaming.
- Pytest for automated testing.
- Docker Compose for containerization.

## 8. Acceptance Criteria

- All required claim endpoints work.
- Authentication protects private endpoints.
- Role permissions are enforced.
- Invalid status transitions are rejected.
- Expense policies and duplicate receipt validation work.
- Notifications can be retrieved and streamed.
- At least 18 automated tests pass.
- Application runs through Docker Compose.
- AI_NOTES.md documents AI-assisted development.