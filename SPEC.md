# ClaimDesk – Project Specification

## 1. Project Overview

ClaimDesk is an employee expense reimbursement management system.

The application allows employees to:
- Create expense claims.
- Add multiple expense items to a claim.
- Upload receipts as proof of expenses.
- Submit claims for approval.
- Track the status of submitted claims.

Managers can review employee claims and approve or reject them.

Finance users can provide additional approval for claims above ₹25,000 and process approved reimbursements using the department's monthly budget.

### Main Objectives

- Simplify employee expense reimbursement.
- Establish a structured approval workflow.
- Prevent duplicate receipt submissions.
- Enforce expense category limits.
- Maintain accurate reimbursement records.
- Notify users when claim statuses change.

## 2. Entities and Relationships

### 2.1 Employee
Represents an employee who creates and submits expense claims.

Attributes:
- employee_id: Integer, unique identifier
- name: String
- email: String, unique
- department: String

### 2.2 Manager
Represents the person responsible for reviewing employee claims.

Attributes:
- manager_id: Integer, unique identifier
- name: String
- email: String, unique

### 2.3 Finance
Represents a finance user responsible for additional claim approvals and reimbursement processing.

Attributes:
- finance_id: Integer, unique identifier
- name: String
- email: String, unique

### 2.4 Claim
Represents an employee expense reimbursement request.

Attributes:
- claim_id: Integer, unique identifier
- employee_id: Integer, foreign key referencing Employee
- manager_id: Integer, foreign key referencing Manager
- total_amount: Decimal
- status: ClaimStatus
- created_at: DateTime

### 2.5 ExpenseLine
Represents an individual expense item within a claim.

Attributes:
- expense_id: Integer, unique identifier
- claim_id: Integer, foreign key referencing Claim
- category: String
- description: String
- amount: Decimal

### 2.6 Receipt
Represents proof of an expense.

Attributes:
- receipt_id: Integer, unique identifier
- expense_id: Integer, foreign key referencing ExpenseLine
- file_name: String
- file_hash: String
- uploaded_at: DateTime

### 2.7 Entity Relationships
- One Employee can create multiple Claims.
- One Manager can review multiple Claims.
- One Finance user can approve multiple Claims.
- One Claim contains multiple ExpenseLines.
- One ExpenseLine can have multiple Receipts.
- Each Claim belongs to one Employee and is assigned to one Manager.

### 2.8 Persistence and Finance Records
- PostgreSQL stores users, claims, expense lines, receipts, budgets, payments, notifications, and outbox events.
- Monetary database columns use `NUMERIC(12,2)`.
- Receipt content hashes and monthly department budgets have database-level unique constraints.
- Claims reserve department budget when fully approved; payment moves that reservation to spent funds.
- Payment records are unique per claim and use a stable idempotency key.
- Notifications are written with business changes in the same transaction and delivered from an outbox.
## 3. Claim Status Workflow

### 3.1 Available Statuses

- DRAFT: Employee is creating or editing a claim.
- SUBMITTED: Employee has submitted the claim for review.
- MANAGER_APPROVED: Manager has approved the claim.
- MANAGER_REJECTED: Manager has rejected the claim.
- FINANCE_APPROVED: Finance has approved a claim requiring additional approval.
- FINANCE_REJECTED: Finance has rejected the claim.
- RETURNED: A reviewer has requested corrections before approval.
- APPROVED: All required approvals are completed.
- PAID: Finance has completed the reimbursement.

### 3.2 Approval Rules

- Every submitted claim requires manager approval.
- Claims with a total amount of ₹25,000 or less require only manager approval.
- Claims above ₹25,000 require both manager and finance approval.
- Claims become APPROVED only after all required approvals are completed.
- Only APPROVED claims can be marked as PAID.

### 3.3 Valid Status Transitions

| Current Status | Next Status | Responsible Actor |
|---|---|---|
| DRAFT | SUBMITTED | Employee |
| SUBMITTED | MANAGER_APPROVED | Manager |
| SUBMITTED | MANAGER_REJECTED | Manager |
| SUBMITTED | RETURNED | Manager |
| MANAGER_APPROVED | APPROVED | System (amount <= ₹25,000) |
| MANAGER_APPROVED | FINANCE_APPROVED | Finance |
| MANAGER_APPROVED | FINANCE_REJECTED | Finance |
| MANAGER_APPROVED | RETURNED | Finance |
| FINANCE_APPROVED | APPROVED | System |
| RETURNED | SUBMITTED | Employee |
| APPROVED | PAID | Finance |

### 3.4 Rejection Rules

- A manager can reject a submitted claim with a rejection reason.
- Finance can reject a claim with a rejection reason.
- Rejected claims are final and cannot be edited.
- Employees cannot resubmit rejected claims.
- Returned claims may be edited by the employee and resubmitted for review.
- A reviewer must provide a reason when returning or rejecting a claim.
- Employees must create a new claim if they want to submit corrected expenses.
- A new claim receives a new claim ID.
- Rejected claims must remain available for historical records and auditing.

### 3.5 Invalid Transitions

The system must prevent the following transitions:

- DRAFT directly to PAID.
- SUBMITTED directly to PAID.
- MANAGER_REJECTED to DRAFT.
- MANAGER_REJECTED to SUBMITTED.
- FINANCE_REJECTED to DRAFT.
- FINANCE_REJECTED to SUBMITTED.
- FINANCE_REJECTED directly to PAID.
- PAID back to DRAFT or SUBMITTED.

Invalid transitions must raise an appropriate custom exception.

## 4. Business Rules

### 4.1 Expense Category Limits

The initial configurable expense category limits are:

| Category | Maximum Amount |
|---|---:|
| Travel | ₹15,000 |
| Food | ₹3,000 |
| Accommodation | ₹10,000 |
| Office Supplies | ₹5,000 |

- Each expense line must belong to a valid category.
- An expense line must not exceed its category limit.
- Category limits must be configurable.
- The initial values are sample assumptions and may be adjusted.

### 4.2 Claim Amount Calculation

- A claim can contain multiple expense lines.
- The total claim amount must be calculated automatically.
- Total amount = Sum of all expense line amounts.
- Manual modification of the calculated total is not allowed.
- All monetary calculations must use Python Decimal.

### 4.3 Duplicate Receipt Detection

- The system must calculate a unique content hash for every uploaded receipt.
- Duplicate receipt content must be detected even if filenames are different.
- A duplicate receipt must raise a DuplicateReceiptError.
- Day 1 implementation will use in-memory duplicate tracking.
- Database-level duplicate protection will be implemented later.

### 4.4 Monetary Validation

- Monetary values must use Decimal instead of float.
- Expense amounts must be greater than zero.
- Monetary values must support two decimal places.
- Expense values with fractional cents are invalid.
- Negative amounts and zero-value expenses are invalid.

### 4.5 Finance Approval Threshold

- Every claim requires manager approval.
- Claims with a total amount less than or equal to ₹25,000 require only manager approval.
- Claims above ₹25,000 require additional Finance approval.
- Only claims with all required approvals can become APPROVED.
- Only APPROVED claims can be marked as PAID.

### 4.6 Rejection Policy

- Rejected claims are final.
- Employees cannot modify or resubmit rejected claims.
- Employees must create a new claim for corrected expenses.
- Historical rejected claims must be retained.

## 5. Acceptance Criteria

### AC-01: Create Claim
- Employee must be able to create a new expense claim.
- A claim must contain at least one expense line before submission.
- Newly created claims must have DRAFT status.

### AC-02: Submit Claim
- Employee must be able to submit a valid draft claim.
- Submitted claims must change their status to SUBMITTED.
- Empty claims cannot be submitted.

### AC-03: Expense Validation
- Expense category must be valid.
- Expense amount must be greater than zero.
- Expense category limits must be enforced.
- Invalid expenses must raise validation errors.

### AC-04: Calculate Claim Total
- System must calculate the total from all expense lines.
- Monetary calculations must use Decimal.
- The calculated total must not be manually overridden.

### AC-05: Manager Approval
- Manager must be able to approve or reject submitted claims.
- Rejection must include a reason.
- Manager approval must trigger the appropriate next status based on the claim amount.

### AC-06: Finance Approval
- Claims above ₹25,000 must require Finance approval.
- Finance must be able to approve or reject eligible claims.
- Claims of ₹25,000 or less must not require additional Finance approval.

### AC-07: Duplicate Receipt Detection
- System must calculate a content hash for uploaded receipts.
- Duplicate receipt contents must be rejected.
- Different filenames with identical contents must be detected as duplicates.

### AC-08: Payment Processing
- Only APPROVED claims can be marked as PAID.
- Finance must perform the payment action.
- Invalid payment transitions must raise custom exceptions.

### AC-09: Rejection Handling
- Rejected claims must be final.
- Rejected claims cannot be edited or resubmitted.
- Employees must create a new claim for corrected expenses.
- Historical rejected claims must remain available for auditing.


## 6. Edge Cases

The system must handle the following exceptional situations.

| No. | Scenario | Expected Behaviour |
|---|---|---|
| 1 | Employee submits an empty claim | Reject submission |
| 2 | Expense amount is zero | Reject expense |
| 3 | Expense amount is negative | Reject expense |
| 4 | Expense exceeds category limit | Raise validation error |
| 5 | Claim total is exactly ₹25,000 | Manager approval only |
| 6 | Claim total is ₹25,001 | Require Finance approval |
| 7 | Same receipt uploaded twice | Raise DuplicateReceiptError |
| 8 | Same receipt uploaded with a different filename | Detect duplicate using file hash |
| 9 | Draft claim directly marked as paid | Raise InvalidClaimStatusError |
| 10 | Rejected claim is edited | Reject modification |
| 11 | Rejected claim is resubmitted | Reject resubmission |
| 12 | Already-paid claim is paid again | Reject duplicate payment |
| 13 | Unknown expense category | Reject expense |
| 14 | Invalid monetary input | Raise validation error |

### 6.1 Boundary Conditions

- An expense equal to its category limit must be accepted.
- An expense exceeding its category limit must be rejected.
- A claim of exactly ₹25,000 requires only manager approval.
- A claim above ₹25,000 requires additional Finance approval.
- Monetary calculations must preserve two decimal places.

### 6.2 Data Integrity

- Claim IDs must be unique.
- Receipt hashes must be tracked to prevent duplicate uploads.
- Rejected and paid claims must not be modified.
- Invalid status transitions must be prevented.
- Historical claim records must be retained.

### 6.3 Day 3 Database Integrity
- Receipt hashes must be unique across the database.
- A monthly budget must be unique per department and cannot be over-reserved.
- Concurrent approvals must lock the budget row and cannot reserve more than the remaining budget.
- A claim can have at most one payment; retrying payment must not charge the budget again.
- Database indexes support employee claim history, submitted-claim review, notifications, and pending outbox work.
