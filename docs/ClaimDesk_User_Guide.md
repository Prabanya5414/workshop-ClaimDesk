# ClaimDesk — User Roles, Login and Application Guide

Prepared: 10 December 2026

Basis: the current application code in this workspace.

**Version note:** This document records the API before the Day 4 frontend was
implemented. For the current browser application, login screens, budget reading,
and notification read status, see the [project README](../README.md) and
[Day 4 specification](DAY4_SPEC.md).

## 1. What the application does

ClaimDesk manages employee expense reimbursement requests. An Employee creates a claim, a Manager reviews it, and Finance records the payment after the required approvals. Claims above ₹25,000 also require Finance approval.

The current application is a FastAPI backend. Users interact with its API through Swagger UI, Postman, or a separately developed client. This repository does not include a dedicated website with login screens or role dashboards.

There are exactly three account roles: **EMPLOYEE**, **MANAGER**, and **FINANCE**. Each account has one role. The `SYSTEM` value in the workflow code represents automatic status changes; it is not a fourth user account or login. A trusted operator can create registration invitations using a command-line script, but there is no Admin account role.

## 2. The three users at a glance

| User | How the account is created | Main responsibility |
|---|---|---|
| Employee | Self-register with name, email, password and department. | Create and submit personal expense claims; track progress and make requested corrections. |
| Manager | Register using a valid Manager invitation for the matching department. | Review submitted claims belonging to employees in the same department. |
| Finance | Register using a valid Finance invitation. | Set monthly department budgets, give additional approval where required, and record approved claims as paid. |

All three users log in using the same email-and-password endpoint. The application determines permissions from the stored account, rather than asking the user to select a role at login.

### Permission comparison

| Action | Employee | Manager | Finance |
|---|---|---|---|
| Log in and view own profile | Yes | Yes | Yes |
| View claim list and details | Own claims | Same-department claims | All departments |
| Create a claim | Yes | No | No |
| Edit a claim | Own DRAFT or RETURNED claims | No | No |
| Delete a claim | Own DRAFT claims only | No | No |
| Upload a receipt | Own DRAFT or RETURNED claims | No | No |
| Submit or resubmit a claim | Own DRAFT or RETURNED claims | No | No |
| Give first approval | No | Same-department SUBMITTED claims | No |
| Give additional approval | No | No | MANAGER_APPROVED claims |
| Return a claim for correction | No | Same-department SUBMITTED claims | MANAGER_APPROVED claims |
| Reject a claim | No | Same-department SUBMITTED claims | MANAGER_APPROVED claims |
| Mark an approved claim as paid | No | No | Yes |
| Set monthly department budgets | No | No | Yes, across departments |
| Read own notifications or receive a live stream | Yes | Yes | Yes |

Managers and Finance can view accessible claims in every status, including drafts. Permission to view a claim does not mean permission to change its current status. Manager and Finance accounts do not inherit Employee claim-creation permissions.

## 3. Registration and login

### 3.1 Registration requirements

Use `POST /auth/register` with a JSON request body.

| Field | Requirement |
|---|---|
| `name` | Required; 2–50 characters. |
| `email` | Required; valid email format and unique in the application. |
| `password` | Required; at least 8 characters. |
| `role` | EMPLOYEE, MANAGER or FINANCE; defaults to EMPLOYEE. |
| `department` | 1–100 characters; defaults to General. |
| `invitation_code` | Required for Manager and Finance registration; must match a valid invitation. |

Department names must match exactly for Manager access and department-bound invitations. For example, use `Data` consistently for the Employee, Manager invitation, Manager registration and department budget. Employee registration currently accepts a department string without a department-approval process.

Successful registration returns the new user's ID, name, email, role and department. It does not return a login token; log in separately afterward. Passwords are stored as hashes and are not included in the response.

The examples below use fictional accounts and sample passwords. They are not pre-existing credentials.

### 3.2 Employee registration

An Employee does not need an invitation. Send this body to `POST /auth/register`:

```json
{
  "name": "Employee Example",
  "email": "employee@example.com",
  "password": "ExampleEmployee#2026",
  "role": "EMPLOYEE",
  "department": "Data"
}
```

### 3.3 Manager registration

A trusted operator first creates a Manager invitation in the application's configured environment:

```text
python -m scripts.create_role_invitation --role MANAGER --department Data
```

The operator supplies the generated invitation code to the intended Manager. The Manager then calls `POST /auth/register`:

```json
{
  "name": "Manager Example",
  "email": "manager@example.com",
  "password": "ExampleManager#2026",
  "role": "MANAGER",
  "department": "Data",
  "invitation_code": "PASTE_THE_GENERATED_MANAGER_CODE_HERE"
}
```

The invitation must be unused, unexpired, issued for MANAGER, and bound to the same department. The script requires a department when creating Manager invitations.

### 3.4 Finance registration

A trusted operator creates a Finance invitation:

```text
python -m scripts.create_role_invitation --role FINANCE
```

The Finance user then calls `POST /auth/register`:

```json
{
  "name": "Finance Example",
  "email": "finance@example.com",
  "password": "ExampleFinance#2026",
  "role": "FINANCE",
  "department": "Finance",
  "invitation_code": "PASTE_THE_GENERATED_FINANCE_CODE_HERE"
}
```

Both types of invitation expire seven days after creation and can be used for one successful registration. Finance invitations can optionally specify `--department`; if specified, registration must match it. This does not restrict Finance's claim access to that department.

The invitation script must connect to the same database as the API. For an application running through Docker Compose, run it inside the API container, for example:

```text
docker compose exec api python -m scripts.create_role_invitation --role MANAGER --department Data
docker compose exec api python -m scripts.create_role_invitation --role FINANCE
```

An invitation is only needed to create the account. It is not required for subsequent logins. There is no API endpoint for users to create invitations or change their account role.

### 3.5 Login — identical for all three roles

Send the registered email and password to `POST /auth/login`:

```json
{
  "email": "employee@example.com",
  "password": "ExampleEmployee#2026"
}
```

For Manager or Finance login, replace these with that account's registered credentials. The response has this structure:

```json
{
  "access_token": "<your JWT access token>",
  "token_type": "bearer"
}
```

Include the token in subsequent protected requests:

```text
Authorization: Bearer <your JWT access token>
```

Call `GET /auth/me` to see the current user's ID, name, email, role and department. The backend validates the token and loads the account from the database before checking permissions.

Access tokens expire after **8 hours** by default (updated from 30 minutes). The duration is configurable through `CLAIMDESK_ACCESS_TOKEN_EXPIRE_MINUTES`; 480 minutes equals 8 hours. Existing tokens keep their original expiry, so sign out and back in after a duration change. Log in again to obtain a new token after expiry. There is no refresh-token endpoint, password reset endpoint or server-side logout endpoint. A client can sign out by discarding its token, but that does not revoke the issued token before expiry.

### 3.6 Trying the application in Swagger UI

Once the API is running on its default local port:

1. Open `http://localhost:8000/docs`.
2. Expand `POST /auth/register`, select **Try it out**, enter the appropriate registration JSON and select **Execute**. Skip this step if the account already exists.
3. Use `POST /auth/login` with the account's email and password.
4. Copy only the returned `access_token` value.
5. Select **Authorize** and paste the token into the HTTPBearer field. Swagger adds the `Bearer` prefix automatically.
6. Call `GET /auth/me` to confirm which role is signed in.
7. Try the endpoints permitted for that role.

To test another role, replace the authorized token with that user's token and check `/auth/me` again. If the API is hosted elsewhere or uses a custom port, use that address instead.

## 4. Employee actions

### 4.1 Create an expense claim

Use `POST /claims` with at least one expense. Every expense needs a category, description and amount. The application assigns the claim to the signed-in Employee, calculates the total and creates it in DRAFT status.

```json
{
  "expenses": [
    {
      "category": "Travel",
      "description": "Taxi to client office",
      "amount": "2500.00"
    },
    {
      "category": "Food",
      "description": "Meal during client visit",
      "amount": "500.00"
    }
  ]
}
```

This creates a ₹3,000 claim. Save the returned `claim_id` and each `expense_id` for later actions. The Employee does not choose a manager or supply the authoritative claim total.

### 4.2 View and track claims

Use `GET /claims` for the Employee's own claims and `GET /claims/{claim_id}` for one claim. Responses include expense details, calculated total, status, creation time and the current review reason, when present.

The list shows newer claim IDs first. It defaults to 50 records; `limit` accepts 1–100. Use the returned `X-Next-Cursor` value as `after_id` for the next page. There is no status-filter parameter, so clients must select relevant statuses from the results.

### 4.3 Edit or delete a claim

- `PUT /claims/{claim_id}` replaces the expense data using a complete expense list.
- `PATCH /claims/{claim_id}` updates selected expense fields. It requires the same number of entries as the existing expense list, in the same order, and at least one supplied field per entry.
- Both update methods work only on the Employee's own DRAFT or RETURNED claims and recalculate the total.
- `DELETE /claims/{claim_id}` deletes only the Employee's own DRAFT claim. Returned, submitted, rejected, approved and paid claims cannot be deleted through this endpoint.

If receipts are attached, a full update cannot change the number of expense lines. Updating the same number preserves expense IDs and receipt attachments by list position, so keep the existing order. The API currently has no receipt-removal endpoint.

### 4.4 Upload receipts

Use `POST /claims/{claim_id}/receipts` with a multipart form containing `file` and, optionally, `expense_id`. If `expense_id` is omitted, the receipt is attached to the first expense.

- The claim must belong to the Employee and be DRAFT or RETURNED.
- The uploaded file must be non-empty and no larger than 10 MiB (10,485,760 bytes).
- An explicitly supplied expense ID must belong to that claim.
- Multiple receipts can be associated with an expense, provided their contents are unique.
- Identical file content is rejected if its hash already exists anywhere in the receipt database, even when the filename differs.

The current service saves receipt metadata and a content hash, not the file bytes. There is no receipt listing, preview or download endpoint, and claim responses do not include receipt records. Submission currently does not require a receipt.

### 4.5 Submit and handle review results

Use `POST /claims/{claim_id}/submit` to move an owned DRAFT or RETURNED claim to SUBMITTED. Managers in the Employee's department receive a notification.

If a claim is RETURNED, read the review reason, make corrections if needed, and submit it again. Resubmission returns it to Manager review, including when Finance originally returned it. The previous review reason is cleared on submission.

If a claim is MANAGER_REJECTED or FINANCE_REJECTED, it is final. The Employee cannot edit, resubmit or delete it. A corrected request requires a new claim. Existing receipt content hashes still prevent duplicate receipt uploads on that new claim.

An Employee cannot review another Employee's claims, approve claims, set budgets or mark claims as paid.

## 5. Manager actions

Managers use `GET /claims` and `GET /claims/{claim_id}` to inspect claims from employees in their own department. Any Manager in that department can review an eligible claim; the API does not assign each claim to an individual Manager.

For a **SUBMITTED** claim in the same department, a Manager can:

| Action | Endpoint | Result |
|---|---|---|
| Approve | `POST /claims/{claim_id}/approve` | At or below ₹25,000: APPROVED after budget reservation. Above ₹25,000: MANAGER_APPROVED, awaiting Finance. |
| Return for correction | `POST /claims/{claim_id}/return` | RETURNED; the Employee can edit and resubmit. |
| Reject | `POST /claims/{claim_id}/reject` | MANAGER_REJECTED; the decision is final for that claim. |

Approval has no required JSON body. Return and rejection require a non-blank reason of up to 500 characters:

```json
{
  "reason": "Please clarify the business purpose of this expense."
}
```

For a claim at or below ₹25,000, Manager approval also attempts final approval and reserves budget. If the current month's department budget is missing or insufficient, approval fails and the claim remains SUBMITTED.

Managers cannot edit employees' expenses, upload receipts on their behalf, review other departments' claims, set budgets or record payments. They cannot return or reject a claim after it has moved beyond their review stage.

## 6. Finance actions

Finance can view claim lists and details across all departments, regardless of the Finance user's own department.

### 6.1 Set a monthly department budget

Use `PUT /claims/budgets/{department}`. For example, send the following body to `PUT /claims/budgets/Data`:

```json
{
  "limit_amount": "100000.00"
}
```

The endpoint creates or updates the budget for the current month according to the server's date. It does not accept a different month in the request. The response contains the department, period start, budget limit, reserved amount and spent amount.

Available budget = limit amount − reserved amount − spent amount.

Final approval reserves the claim amount. Recording payment moves that amount from reserved to spent. Finance cannot reduce the budget below the sum already reserved and spent. A missing budget or insufficient available funds blocks final approval; no partial approval is saved.

There is no separate budget-list or budget-read endpoint. Finance sees budget values in the budget update response.

### 6.2 Perform additional claim review

Claims above ₹25,000 reach Finance after Manager approval, with status MANAGER_APPROVED. Finance can then:

| Action | Endpoint | Result |
|---|---|---|
| Approve | `POST /claims/{claim_id}/approve` | APPROVED, if the department budget can be reserved. |
| Return for correction | `POST /claims/{claim_id}/return` | RETURNED; Employee corrections go through Manager review again. |
| Reject | `POST /claims/{claim_id}/reject` | FINANCE_REJECTED; the claim becomes final. |

Return and rejection use the same required reason body as Manager review. Finance cannot skip Manager approval or approve a DRAFT or SUBMITTED claim. Claims at or below ₹25,000 go directly to APPROVED after Manager approval and do not need an additional Finance approval action.

### 6.3 Record payment

Use `POST /claims/{claim_id}/pay` for an APPROVED claim. This action:

1. Changes the claim status to PAID.
2. Creates a payment record for the full claim amount.
3. Moves the reserved budget amount into spent funds.
4. Creates a notification for the Employee.

Repeating the payment request for an already-paid claim with its payment record returns the existing result without creating a second payment or spending the budget again.

This endpoint records payment inside ClaimDesk. It does not transfer money to a bank account or call a payment provider. Partial payments, reversals and refunds are not implemented.

## 7. Claim lifecycle

### Claims of ₹25,000 or less

```text
Employee creates → DRAFT
Employee submits → SUBMITTED
Manager approves + budget is reserved → APPROVED
Finance records payment → PAID
```

### Claims above ₹25,000

```text
Employee creates → DRAFT
Employee submits → SUBMITTED
Manager approves → MANAGER_APPROVED
Finance approves + budget is reserved → APPROVED
Finance records payment → PAID
```

### Corrections and rejection

```text
SUBMITTED → Manager returns → RETURNED
MANAGER_APPROVED → Finance returns → RETURNED
RETURNED → Employee resubmits → SUBMITTED

SUBMITTED → Manager rejects → MANAGER_REJECTED (final)
MANAGER_APPROVED → Finance rejects → FINANCE_REJECTED (final)
```

Exactly ₹25,000 needs Manager approval only. ₹25,000.01 and higher need both Manager and Finance approval. Budget availability is checked when a claim becomes fully approved, using the approval month's budget rather than the claim creation month.

The code also defines FINANCE_APPROVED. It is immediately followed by APPROVED within the Finance approval request, so users normally see APPROVED in the response. For smaller claims, MANAGER_APPROVED is similarly passed through during the Manager approval request.

## 8. Expense rules

| Category — use this exact spelling | Maximum per expense line |
|---|---|
| Travel | ₹15,000.00 |
| Food | ₹3,000.00 |
| Accommodation | ₹10,000.00 |
| Office Supplies | ₹5,000.00 |

Each claim must contain at least one expense. An amount must be greater than zero and have no fractional cents. Each description must contain at least two characters; the database column is sized to 500 characters. The system calculates the total by adding the expense amounts.

Category limits apply to each expense line, not the combined category total for a claim. A claim may therefore exceed ₹25,000 using several individually valid expenses. The limits and approval threshold are defined in code; no user-facing endpoint changes them.

The existing project specification expresses amounts in Indian rupees, so this guide uses ₹. The API has no currency field or currency-conversion feature.

## 9. Notifications

Each user can access only their own notifications:

- `GET /notifications` returns stored notifications.
- `GET /notifications/stream` provides Server-Sent Events for live updates and also requires the bearer token. A reconnecting client can provide the last received event ID in the `Last-Event-ID` header.

| Event | Who receives a notification |
|---|---|
| Employee submits or resubmits a claim | All Managers in the Employee's department |
| Manager approves a claim above ₹25,000 | All Finance users |
| A claim becomes fully APPROVED | The Employee who owns the claim |
| Manager or Finance returns a claim | The Employee, with the reason |
| Manager or Finance rejects a claim | The Employee, with the reason |
| Finance records payment | The Employee |

Finance does not currently receive a notification when Manager approval directly completes a claim of ₹25,000 or less. Finance can find these claims by viewing the claim list and checking for APPROVED status.

Notifications are stored in the database, and delivery tasks are processed through an outbox. The delivery function currently prints to the application console; it does not send actual email or SMS. The response includes `is_read`, but there is no endpoint to mark notifications as read or delete them.

## 10. Complete API action reference

All endpoints below require a bearer token except registration, login, the welcome endpoint and the health endpoint.

| Method and path | Who can use it | Purpose or condition |
|---|---|---|
| `POST /auth/register` | Public; invitation for privileged roles | Create an account. |
| `POST /auth/login` | Public | Exchange registered credentials for a token. |
| `GET /auth/me` | All signed-in users | Read own profile. |
| `POST /claims` | Employee | Create a DRAFT claim. |
| `GET /claims` | All signed-in users | List claims within role-based visibility. |
| `GET /claims/{claim_id}` | All signed-in users | Read a claim within role-based visibility. |
| `PUT /claims/{claim_id}` | Owning Employee | Replace expense data on DRAFT or RETURNED claims. |
| `PATCH /claims/{claim_id}` | Owning Employee | Update fields on existing DRAFT or RETURNED expenses. |
| `DELETE /claims/{claim_id}` | Owning Employee | Delete a DRAFT claim. |
| `POST /claims/{claim_id}/receipts` | Owning Employee | Upload receipt metadata for DRAFT or RETURNED claims. |
| `POST /claims/{claim_id}/submit` | Owning Employee | Submit a DRAFT or RETURNED claim. |
| `POST /claims/{claim_id}/approve` | Manager or Finance | Approve at the role's permitted review stage. |
| `POST /claims/{claim_id}/return` | Manager or Finance | Return an eligible claim with a reason. |
| `POST /claims/{claim_id}/reject` | Manager or Finance | Reject an eligible claim with a reason. |
| `POST /claims/{claim_id}/pay` | Finance | Record payment for an APPROVED claim; safe retry for PAID. |
| `PUT /claims/budgets/{department}` | Finance | Set the current month's budget. |
| `GET /notifications` | All signed-in users | Read own stored notifications. |
| `GET /notifications/stream` | All signed-in users | Stream own notifications. |
| `GET /` | Public | Read the application welcome response. |
| `GET /health` | Public | Check API/database health. |

Interactive API documentation is also available at `/docs`, with the generated API schema at `/openapi.json`.

## 11. Common errors and their meaning

| HTTP response | Typical cause | Next step |
|---|---|---|
| 400 Bad Request | Claim is at the wrong stage; empty receipt; submitting twice. | Check the claim status and the operation's conditions. |
| 401 Unauthorized | Wrong login credentials; missing, invalid or expired token. | Check credentials or log in and authorize again. |
| 403 Forbidden | Wrong role, another Employee's claim, Manager department mismatch, or invalid invitation. | Use an account with access; check the invitation role and department when registering. |
| 404 Not Found | Unknown claim, or an expense ID that is not part of the claim. | Check the returned IDs. |
| 409 Conflict | Duplicate email or receipt, insufficient/missing budget, or changing expense count after receipts were attached. | Read the error detail and resolve that specific conflict. |
| 413 Content Too Large | Receipt exceeds 10 MiB. | Use a smaller file. |
| 422 Validation Error | Missing or invalid fields, invalid category or amount, blank reason, or invalid PATCH structure. | Correct the request using the documented schema. |

There are no default login credentials created automatically at application startup. `create_test_users.py` can create development Manager and Finance accounts using `CLAIMDESK_MANAGER_EMAIL`, `CLAIMDESK_MANAGER_PASSWORD`, `CLAIMDESK_FINANCE_EMAIL`, and `CLAIMDESK_FINANCE_PASSWORD`. It requires all four variables, uses department General, and refuses to run when `CLAIMDESK_ENV=production`. It does not reset the passwords of existing accounts.

Credentials found in automated test fixtures belong to the isolated test database and do not establish accounts in a running application.

## 12. Example walkthrough for all three users

1. A trusted operator issues a Data Manager invitation and a Finance invitation.
2. An Employee registers in Data; the Manager registers in Data using the matching invitation; Finance registers using its invitation.
3. Each user logs in and obtains a separate token.
4. Finance sets the current month's Data budget to ₹100,000.
5. The Employee creates a claim with Travel ₹15,000, Accommodation ₹10,000 and Food ₹1,000, totaling ₹26,000. Each line meets its category limit.
6. The Employee optionally uploads unique receipts and submits the claim. Data Managers receive notifications.
7. A Data Manager reviews and approves it. The status becomes MANAGER_APPROVED, and Finance users receive notifications.
8. Finance approves it. The status becomes APPROVED, ₹26,000 is reserved, and the Employee receives a notification.
9. Finance records payment. The status becomes PAID, reserved funds return to zero for this claim, spent funds increase by ₹26,000, and the Employee receives a payment notification.
10. The Employee reads the updated status and notifications. If there were no other claims, the department's remaining available budget is ₹74,000.

For a ₹3,000 claim, step 7 completes final approval and reserves budget; Finance proceeds directly to recording payment.

## 13. Scope and implementation notes

This guide describes the current executable API. Older specification wording and standalone demonstration scripts may describe different stages of the project.

| Area | Current implementation |
|---|---|
| User interface | API and Swagger UI; no dedicated role dashboards. |
| Account management | Registration, login and own-profile retrieval; no profile editing, password change/reset, email verification or role-management endpoint. |
| Manager assignment | Matching Employee and Manager departments; no individual manager assignment in the persisted API claim. |
| Receipts | Metadata/hash storage and duplicate detection; no retained file content, retrieval or removal API. |
| Payments | Internal payment and budget records; no external transfer integration. |
| Notifications | Stored notifications and live stream; console-based delivery; no read-state update endpoint. |
| Review history | Current review reason and event notifications; no dedicated full approval-history endpoint or recorded reviewer identity on the claim. |
| Storage | Docker Compose uses PostgreSQL. Without DATABASE_URL, the database module defaults to local SQLite. Automated API tests use in-memory SQLite. |

### Code references

| Topic | Main source files |
|---|---|
| Registration, login and profile | `app/routers/auth.py`, `app/services/auth_service.py`, `app/schemas/auth.py` |
| Passwords, tokens and access checks | `app/core/security.py`, `app/core/config.py`, `app/core/dependencies.py` |
| Invitation creation and development users | `scripts/create_role_invitation.py`, `create_test_users.py` |
| Claim actions, department access, budgets and payment | `app/routers/claims.py`, `app/schemas/claim.py` |
| Expense limits and approval stages | `claims_domain/policies.py`, `claims_domain/approval.py`, `claims_domain/workflow.py` |
| Receipt handling | `app/services/receipt_service.py`, `app/db/models.py` |
| Notifications | `app/routers/notifications.py`, `app/services/notification_service.py`, `app/services/outbox_service.py`, `claims_domain/notifier.py` |
| Data and deployment | `app/db/models.py`, `app/db/session.py`, `migrations/`, `docker-compose.yml`, `Dockerfile` |
| Automated behavior checks | `tests/test_auth.py`, `tests/test_claims.py`, `tests/test_notifications.py`, `tests/test_security.py`, `tests/test_domain_models.py`, `tests/test_main.py` |

### Verification

The existing automated suite was run with `.venv\Scripts\python.exe -m pytest tests -q`: **38 tests passed**. These tests use an isolated in-memory SQLite database and cover registration, login, access restrictions, claim review, receipts, budgets, payment retries and notifications. This result does not verify a deployed PostgreSQL instance or external payment/email services. No application behavior was changed to prepare this document.
