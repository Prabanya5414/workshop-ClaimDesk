import uuid
from datetime import date, datetime, timezone

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Response,
    UploadFile,
    status,
)
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.dependencies import get_current_user, require_role
from app.db.models import (
    Budget,
    Claim,
    ExpenseLine,
    Notification,
    OutboxEvent,
    Payment,
    User,
)
from app.db.session import get_db
from app.schemas.claim import (
    BudgetResponse,
    BudgetUpdate,
    ClaimCreate,
    ClaimPatch,
    ClaimResponse,
    ClaimReviewRequest,
    ClaimUpdate,
    ExpenseCreate,
)
from app.services.outbox_service import process_outbox_batch
from app.services.receipt_service import upload_receipt
from claims_domain.approval import requires_finance_approval
from claims_domain.calculations import calculate_claim_total
from claims_domain.exceptions import (
    DuplicateReceiptError,
    InvalidClaimStatusError,
)
from claims_domain.workflow import (
    ClaimStatus,
    UserRole,
    validate_role_transition,
    validate_transition,
)

MAX_RECEIPT_BYTES = 10 * 1024 * 1024

router = APIRouter(prefix="/claims", tags=["Claims"])


def _get_claim(db: Session, claim_id: int, lock: bool = False) -> Claim:
    statement = (
        select(Claim)
        .options(
            selectinload(Claim.expenses).selectinload(ExpenseLine.receipts)
        )
        .where(Claim.claim_id == claim_id)
    )
    if lock:
        statement = statement.with_for_update()
    claim = db.scalar(statement)
    if claim is None:
        raise HTTPException(status_code=404, detail="Claim not found")
    return claim


def _apply_transition(
    claim: Claim,
    role: str,
    new_status: ClaimStatus,
    reason: str | None = None,
) -> None:
    current_status = ClaimStatus(claim.status)
    try:
        validate_transition(current_status, new_status)
        validate_role_transition(UserRole(role), current_status, new_status)
    except InvalidClaimStatusError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except PermissionError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error

    claim.status = new_status.value
    claim.review_reason = reason


def _is_editable(claim: Claim) -> bool:
    return claim.status in {
        ClaimStatus.DRAFT.value,
        ClaimStatus.RETURNED.value,
    }


def _add_notification(
    db: Session,
    recipient: str,
    message: str,
    claim_id: int,
) -> None:
    notification = Notification(
        recipient=recipient,
        claim_id=claim_id,
        message=message,
        created_at=datetime.now(timezone.utc),
        is_read=False,
    )
    db.add(notification)
    db.flush()
    db.add(
        OutboxEvent(
            event_type="notification.created",
            payload={
                "notification_id": notification.notification_id,
                "recipient": recipient,
                "message": message,
                "claim_id": claim_id,
            },
        )
    )


def _notify_role(
    db: Session,
    role: str,
    message: str,
    claim_id: int,
) -> None:
    recipients = db.scalars(select(User.email).where(User.role == role)).all()
    for recipient in recipients:
        _add_notification(db, recipient, message, claim_id)


def _notify_department_managers(
    db: Session,
    department: str,
    message: str,
    claim_id: int,
) -> None:
    recipients = db.scalars(
        select(User.email).where(
            User.role == UserRole.MANAGER.value,
            User.department == department,
        )
    ).all()
    for recipient in recipients:
        _add_notification(db, recipient, message, claim_id)


def _ensure_manager_department(
    db: Session,
    claim: Claim,
    current_user: dict,
) -> None:
    employee = db.get(User, claim.employee_id)
    if employee.department != current_user["department"]:
        raise HTTPException(
            status_code=403,
            detail="Managers can only review claims from their department",
        )


def _reserve_budget(db: Session, claim: Claim) -> None:
    employee = db.get(User, claim.employee_id)
    period_start = date.today().replace(day=1)
    budget = db.scalar(
        select(Budget)
        .where(
            Budget.department == employee.department,
            Budget.period_start == period_start,
        )
        .with_for_update()
    )
    if budget is None:
        raise HTTPException(
            status_code=409,
            detail=(
                f"No budget is configured for {employee.department} "
                f"for {period_start:%Y-%m}"
            ),
        )

    available = budget.limit_amount - budget.reserved_amount - budget.spent_amount
    if claim.total_amount > available:
        raise HTTPException(
            status_code=409,
            detail="Claim exceeds the department's remaining monthly budget",
        )

    budget.reserved_amount += claim.total_amount
    claim.budget_id = budget.budget_id


def _release_budget_for_payment(db: Session, claim: Claim) -> None:
    if claim.budget_id is None:
        raise HTTPException(
            status_code=409,
            detail="Approved claim has no reserved budget",
        )
    budget = db.scalar(
        select(Budget)
        .where(Budget.budget_id == claim.budget_id)
        .with_for_update()
    )
    if budget is None or budget.reserved_amount < claim.total_amount:
        raise HTTPException(
            status_code=409,
            detail="Budget reservation is missing or inconsistent",
        )

    budget.reserved_amount -= claim.total_amount
    budget.spent_amount += claim.total_amount


def _response(claim: Claim) -> ClaimResponse:
    return ClaimResponse.model_validate(claim)


def _replace_expenses(claim: Claim, expenses: list[ExpenseCreate]) -> None:
    if len(claim.expenses) == len(expenses):
        for existing, updated in zip(claim.expenses, expenses):
            existing.category = updated.category
            existing.description = updated.description
            existing.amount = updated.amount
    else:
        if any(expense.receipts for expense in claim.expenses):
            raise HTTPException(
                status_code=409,
                detail="Remove uploaded receipts before changing the expense count",
            )
        claim.expenses.clear()
        claim.expenses.extend(
            ExpenseLine(
                category=expense.category,
                description=expense.description,
                amount=expense.amount,
            )
            for expense in expenses
        )
    claim.total_amount = calculate_claim_total(expenses)


@router.post(
    "",
    response_model=ClaimResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_claim(
    claim_data: ClaimCreate,
    current_user: dict = Depends(require_role("EMPLOYEE")),
    db: Session = Depends(get_db),
):
    claim = Claim(
        employee_id=current_user["user_id"],
        total_amount=calculate_claim_total(claim_data.expenses),
        status=ClaimStatus.DRAFT.value,
        created_at=datetime.now(timezone.utc),
        expenses=[
            ExpenseLine(
                category=expense.category,
                description=expense.description,
                amount=expense.amount,
            )
            for expense in claim_data.expenses
        ],
    )
    db.add(claim)
    db.commit()
    db.refresh(claim)
    return _response(claim)


@router.get("", response_model=list[ClaimResponse])
async def get_all_claims(
    response: Response,
    limit: int = Query(default=50, ge=1, le=100),
    after_id: int | None = Query(default=None, gt=0),
    claim_status: list[ClaimStatus] | None = Query(default=None, alias="status"),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    statement = select(Claim).options(selectinload(Claim.expenses))
    if current_user["role"] == UserRole.EMPLOYEE.value:
        statement = statement.where(
            Claim.employee_id == current_user["user_id"]
        )
    elif current_user["role"] == UserRole.MANAGER.value:
        statement = statement.join(User).where(
            User.department == current_user["department"]
        )
    if after_id is not None:
        statement = statement.where(Claim.claim_id < after_id)
    if claim_status:
        statement = statement.where(Claim.status.in_([item.value for item in claim_status]))
    claims = db.scalars(
        statement.order_by(Claim.claim_id.desc()).limit(limit)
    ).all()
    if len(claims) == limit:
        response.headers["X-Next-Cursor"] = str(claims[-1].claim_id)
    return [_response(claim) for claim in claims]


@router.get("/budgets", response_model=list[BudgetResponse])
async def get_monthly_budgets(
    current_user: dict = Depends(require_role("FINANCE")),
    db: Session = Depends(get_db),
):
    """Return the current month's budgets without changing their limits."""
    period_start = date.today().replace(day=1)
    budgets = db.scalars(
        select(Budget)
        .where(Budget.period_start == period_start)
        .order_by(Budget.department)
    ).all()
    return [BudgetResponse.model_validate(budget) for budget in budgets]


@router.get("/{claim_id}", response_model=ClaimResponse)
async def get_claim_by_id(
    claim_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    claim = _get_claim(db, claim_id)
    if (
        current_user["role"] == UserRole.EMPLOYEE.value
        and claim.employee_id != current_user["user_id"]
    ):
        raise HTTPException(
            status_code=403,
            detail="You cannot access another employee's claim",
        )
    if current_user["role"] == UserRole.MANAGER.value:
        _ensure_manager_department(db, claim, current_user)
    return _response(claim)


@router.put("/{claim_id}", response_model=ClaimResponse)
async def update_claim(
    claim_id: int,
    claim_data: ClaimUpdate,
    current_user: dict = Depends(require_role("EMPLOYEE")),
    db: Session = Depends(get_db),
):
    claim = _get_claim(db, claim_id, lock=True)
    if claim.employee_id != current_user["user_id"]:
        raise HTTPException(
            status_code=403,
            detail="You cannot update another employee's claim",
        )
    if not _is_editable(claim):
        raise HTTPException(
            status_code=400,
            detail="Only DRAFT or RETURNED claims can be updated",
        )

    _replace_expenses(claim, claim_data.expenses)
    db.commit()
    return _response(claim)


@router.patch("/{claim_id}", response_model=ClaimResponse)
async def patch_claim(
    claim_id: int,
    claim_data: ClaimPatch,
    current_user: dict = Depends(require_role("EMPLOYEE")),
    db: Session = Depends(get_db),
):
    claim = _get_claim(db, claim_id, lock=True)
    if claim.employee_id != current_user["user_id"]:
        raise HTTPException(
            status_code=403,
            detail="You cannot update another employee's claim",
        )
    if not _is_editable(claim):
        raise HTTPException(
            status_code=400,
            detail="Only DRAFT or RETURNED claims can be updated",
        )
    if "expenses" not in claim_data.model_fields_set:
        raise HTTPException(status_code=422, detail="Provide expenses to update")
    if claim_data.expenses is None:
        raise HTTPException(status_code=422, detail="Expenses cannot be null")
    if len(claim_data.expenses) != len(claim.expenses):
        raise HTTPException(
            status_code=422,
            detail="PATCH must contain the same number of expenses",
        )

    updated_expenses = []
    try:
        for old_expense, new_expense in zip(
            claim.expenses,
            claim_data.expenses,
        ):
            expense_data = {
                "category": old_expense.category,
                "description": old_expense.description,
                "amount": old_expense.amount,
            }
            changes = new_expense.model_dump(exclude_unset=True)
            if not changes:
                raise HTTPException(
                    status_code=422,
                    detail="Each expense must contain at least one field to update",
                )
            expense_data.update(changes)
            updated_expenses.append(ExpenseCreate.model_validate(expense_data))
    except ValidationError as error:
        raise HTTPException(status_code=422, detail=error.errors()) from error

    _replace_expenses(claim, updated_expenses)
    db.commit()
    return _response(claim)


@router.delete("/{claim_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_claim(
    claim_id: int,
    current_user: dict = Depends(require_role("EMPLOYEE")),
    db: Session = Depends(get_db),
):
    claim = _get_claim(db, claim_id, lock=True)
    if claim.employee_id != current_user["user_id"]:
        raise HTTPException(
            status_code=403,
            detail="You cannot delete another employee's claim",
        )
    if claim.status != ClaimStatus.DRAFT.value:
        raise HTTPException(status_code=400, detail="Only DRAFT claims can be deleted")
    db.delete(claim)
    db.commit()


@router.post("/{claim_id}/submit", response_model=ClaimResponse)
async def submit_claim(
    claim_id: int,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(require_role("EMPLOYEE")),
    db: Session = Depends(get_db),
):
    claim = _get_claim(db, claim_id, lock=True)
    if claim.employee_id != current_user["user_id"]:
        raise HTTPException(
            status_code=403,
            detail="You cannot submit another employee's claim",
        )
    _apply_transition(
        claim,
        current_user["role"],
        ClaimStatus.SUBMITTED,
    )
    claim.review_reason = None
    employee = db.get(User, claim.employee_id)
    _notify_department_managers(
        db,
        employee.department,
        f"Claim {claim_id} has been submitted for review.",
        claim_id,
    )
    db.commit()
    background_tasks.add_task(process_outbox_batch)
    return _response(claim)


@router.post("/{claim_id}/approve", response_model=ClaimResponse)
async def approve_claim(
    claim_id: int,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(require_role("MANAGER", "FINANCE")),
    db: Session = Depends(get_db),
):
    claim = _get_claim(db, claim_id, lock=True)
    role = current_user["role"]

    if role == UserRole.MANAGER.value:
        _ensure_manager_department(db, claim, current_user)
        _apply_transition(claim, role, ClaimStatus.MANAGER_APPROVED)
        if requires_finance_approval(claim.total_amount):
            _notify_role(
                db,
                UserRole.FINANCE.value,
                f"Claim {claim_id} requires Finance approval.",
                claim_id,
            )
        else:
            _apply_transition(
                claim,
                UserRole.SYSTEM.value,
                ClaimStatus.APPROVED,
            )
            _reserve_budget(db, claim)
    else:
        _apply_transition(claim, role, ClaimStatus.FINANCE_APPROVED)
        _apply_transition(
            claim,
            UserRole.SYSTEM.value,
            ClaimStatus.APPROVED,
        )
        _reserve_budget(db, claim)

    if claim.status == ClaimStatus.APPROVED.value:
        employee = db.get(User, claim.employee_id)
        _add_notification(
            db,
            employee.email,
            f"Your claim {claim_id} has been approved.",
            claim_id,
        )
    db.commit()
    background_tasks.add_task(process_outbox_batch)
    return _response(claim)


@router.post("/{claim_id}/reject", response_model=ClaimResponse)
async def reject_claim(
    claim_id: int,
    review: ClaimReviewRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(require_role("MANAGER", "FINANCE")),
    db: Session = Depends(get_db),
):
    claim = _get_claim(db, claim_id, lock=True)
    role = current_user["role"]
    if role == UserRole.MANAGER.value:
        _ensure_manager_department(db, claim, current_user)
    new_status = (
        ClaimStatus.MANAGER_REJECTED
        if role == UserRole.MANAGER.value
        else ClaimStatus.FINANCE_REJECTED
    )
    _apply_transition(claim, role, new_status, reason=review.reason)
    employee = db.get(User, claim.employee_id)
    _add_notification(
        db,
        employee.email,
        f"Your claim {claim_id} has been rejected: {review.reason}",
        claim_id,
    )
    db.commit()
    background_tasks.add_task(process_outbox_batch)
    return _response(claim)


@router.post("/{claim_id}/return", response_model=ClaimResponse)
async def return_claim(
    claim_id: int,
    review: ClaimReviewRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(require_role("MANAGER", "FINANCE")),
    db: Session = Depends(get_db),
):
    claim = _get_claim(db, claim_id, lock=True)
    role = current_user["role"]
    if role == UserRole.MANAGER.value:
        _ensure_manager_department(db, claim, current_user)
    allowed_status = (
        ClaimStatus.SUBMITTED.value
        if role == UserRole.MANAGER.value
        else ClaimStatus.MANAGER_APPROVED.value
    )
    if claim.status != allowed_status:
        raise HTTPException(
            status_code=400,
            detail=f"Only {allowed_status} claims can be returned by {role.title()}",
        )
    _apply_transition(
        claim,
        role,
        ClaimStatus.RETURNED,
        reason=review.reason,
    )
    employee = db.get(User, claim.employee_id)
    _add_notification(
        db,
        employee.email,
        f"Your claim {claim_id} was returned for changes: {review.reason}",
        claim_id,
    )
    db.commit()
    background_tasks.add_task(process_outbox_batch)
    return _response(claim)


@router.post("/{claim_id}/pay", response_model=ClaimResponse)
async def pay_claim(
    claim_id: int,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(require_role("FINANCE")),
    db: Session = Depends(get_db),
):
    claim = _get_claim(db, claim_id, lock=True)
    if claim.status == ClaimStatus.PAID.value:
        payment = db.scalar(
            select(Payment).where(Payment.claim_id == claim.claim_id)
        )
        if payment is not None:
            return _response(claim)
        raise HTTPException(
            status_code=409,
            detail="Paid claim is missing its payment record",
        )

    _apply_transition(claim, current_user["role"], ClaimStatus.PAID)
    _release_budget_for_payment(db, claim)
    db.add(
        Payment(
            claim_id=claim.claim_id,
            idempotency_key=uuid.uuid5(
                uuid.NAMESPACE_URL,
                f"claimdesk:payment:{claim.claim_id}",
            ),
            amount=claim.total_amount,
            paid_at=datetime.now(timezone.utc),
        )
    )
    employee = db.get(User, claim.employee_id)
    _add_notification(
        db,
        employee.email,
        f"Your claim {claim_id} has been paid successfully.",
        claim_id,
    )
    db.commit()
    background_tasks.add_task(process_outbox_batch)
    return _response(claim)


@router.post("/{claim_id}/receipts", status_code=status.HTTP_201_CREATED)
async def add_receipt(
    claim_id: int,
    file: UploadFile = File(...),
    expense_id: int | None = Form(default=None),
    current_user: dict = Depends(require_role("EMPLOYEE")),
    db: Session = Depends(get_db),
):
    claim = _get_claim(db, claim_id)
    if claim.employee_id != current_user["user_id"]:
        raise HTTPException(
            status_code=403,
            detail="You cannot upload receipts to another employee's claim",
        )
    if not _is_editable(claim):
        raise HTTPException(
            status_code=400,
            detail="Receipts can only be added to DRAFT or RETURNED claims",
        )
    if not claim.expenses:
        raise HTTPException(
            status_code=400,
            detail="Add an expense before uploading its receipt",
        )

    expense = next(
        (
            item for item in claim.expenses
            if item.expense_id == expense_id
        ),
        None,
    ) if expense_id is not None else claim.expenses[0]
    if expense is None:
        raise HTTPException(
            status_code=404,
            detail="Expense not found in this claim",
        )

    file_content = await file.read(MAX_RECEIPT_BYTES + 1)
    if not file_content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    if len(file_content) > MAX_RECEIPT_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Receipt exceeds the 10 MB upload limit",
        )

    try:
        receipt = upload_receipt(
            db,
            expense.expense_id,
            file.filename or "unknown",
            file_content,
        )
        db.commit()
    except DuplicateReceiptError as error:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail=str(error),
        ) from error

    return {
        "message": "Receipt uploaded successfully",
        "claim_id": claim_id,
        "expense_id": expense.expense_id,
        "filename": receipt.file_name,
        "file_hash": receipt.file_hash,
    }


@router.put("/budgets/{department}", response_model=BudgetResponse)
async def set_monthly_budget(
    department: str,
    budget_data: BudgetUpdate,
    current_user: dict = Depends(require_role("FINANCE")),
    db: Session = Depends(get_db),
):
    period_start = date.today().replace(day=1)
    budget = db.scalar(
        select(Budget)
        .where(
            Budget.department == department,
            Budget.period_start == period_start,
        )
        .with_for_update()
    )
    if budget is None:
        budget = Budget(
            department=department,
            period_start=period_start,
            limit_amount=budget_data.limit_amount,
        )
        db.add(budget)
    else:
        committed_amount = budget.reserved_amount + budget.spent_amount
        if budget_data.limit_amount < committed_amount:
            raise HTTPException(
                status_code=409,
                detail="Budget limit cannot be lower than reserved and spent funds",
            )
        budget.limit_amount = budget_data.limit_amount

    db.commit()
    db.refresh(budget)
    return BudgetResponse(
        budget_id=budget.budget_id,
        department=budget.department,
        period_start=budget.period_start,
        limit_amount=budget.limit_amount,
        reserved_amount=budget.reserved_amount,
        spent_amount=budget.spent_amount,
    )
