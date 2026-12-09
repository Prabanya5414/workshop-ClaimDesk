
from fastapi import APIRouter, status
from datetime import datetime, timezone
from fastapi import HTTPException
from app.schemas.claim import ClaimPatch, ExpenseCreate
from pydantic import ValidationError
from fastapi import Depends
from app.core.dependencies import require_role
from app.core.dependencies import get_current_user
from fastapi import UploadFile, File
from claims_domain.exceptions import DuplicateReceiptError
from app.services.receipt_service import upload_receipt
from app.services.notification_service import create_notification
from app.services.auth_service import users_db
from app.schemas.claim import (
    ClaimCreate,
    ClaimUpdate,
    ClaimResponse,
    ExpenseResponse
)
from app.schemas.claim import (
    ClaimCreate,
    ClaimResponse,
    ExpenseResponse
)
from claims_domain.calculations import calculate_claim_total

router = APIRouter(
    prefix="/claims",
    tags=["Claims"]
)

# Temporary in-memory storage
claims_db = {}

# Temporary ID generator
next_claim_id = 1


# POST /claims - Create a new claim
@router.post(
    "",
    response_model=ClaimResponse,
    status_code=status.HTTP_201_CREATED
)
async def create_claim(
    claim_data: ClaimCreate,
    current_user: dict = Depends(require_role("EMPLOYEE"))
):

    global next_claim_id

    total_amount = calculate_claim_total(claim_data.expenses)

    expenses_response = [
        ExpenseResponse(
            category=expense.category,
            description=expense.description,
            amount=expense.amount
        )
        for expense in claim_data.expenses
    ]

    claim = ClaimResponse(
        claim_id=next_claim_id,
        employee_id=current_user["user_id"],
        total_amount=total_amount,
        status="DRAFT",
        expenses=expenses_response,
        created_at=datetime.now(timezone.utc)
    )

    claims_db[next_claim_id] = claim
    next_claim_id += 1

    return claim


# GET /claims - Retrieve all claims

@router.get(
    "",
    response_model=list[ClaimResponse]
)
async def get_all_claims(
    current_user: dict = Depends(get_current_user)
):
    # Managers and Finance can view all claims
    if current_user["role"] in ["MANAGER", "FINANCE"]:
        return list(claims_db.values())

    # Employees can view only their own claims
    return [
        claim
        for claim in claims_db.values()
        if claim.employee_id == current_user["user_id"]
    ]


# GET /claims/{claim_id} - Retrieve one claim

@router.get(
    "/{claim_id}",
    response_model=ClaimResponse
)
async def get_claim_by_id(
    claim_id: int,
    current_user: dict = Depends(get_current_user)
):
    claim = claims_db.get(claim_id)

    # Check whether claim exists
    if claim is None:
        raise HTTPException(
            status_code=404,
            detail="Claim not found"
        )

    # Employees can access only their own claims
    if (
        current_user["role"] == "EMPLOYEE"
        and claim.employee_id != current_user["user_id"]
    ):
        raise HTTPException(
            status_code=403,
            detail="You cannot access another employee's claim"
        )

    return claim


# PUT /claims/{claim_id} - Update an existing claim
@router.put(
    "/{claim_id}",
    response_model=ClaimResponse
)
async def update_claim(
    claim_id: int,
    claim_data: ClaimUpdate,
    current_user: dict = Depends(require_role("EMPLOYEE"))
):

    # Step 1: Check whether claim exists
    claim = claims_db.get(claim_id)

    if claim is None:
        raise HTTPException(
            status_code=404,
            detail="Claim not found"
        )
    if claim.employee_id != current_user["user_id"]:
        raise HTTPException(
            status_code=403,
            detail="You cannot update another employee's claim"
        )
    # Step 2: Allow updates only for DRAFT claims
    if claim.status != "DRAFT":
        raise HTTPException(
            status_code=400,
            detail="Only DRAFT claims can be updated"
        )

    # Step 3: Calculate updated total amount
    total_amount = calculate_claim_total(claim_data.expenses)

    # Step 4: Convert expenses into response objects
    expenses_response = [
        ExpenseResponse(
            category=expense.category,
            description=expense.description,
            amount=expense.amount
        )
        for expense in claim_data.expenses
    ]

    # Step 5: Create updated claim
    updated_claim = claim.model_copy(
        update={
            "total_amount": total_amount,
            "expenses": expenses_response
        }
    )

    # Step 6: Save updated claim
    claims_db[claim_id] = updated_claim

    return updated_claim


# PATCH /claims/{claim_id} - Partially update a claim
@router.patch(
    "/{claim_id}",
    response_model=ClaimResponse
)
async def patch_claim(
    claim_id: int,
    claim_data: ClaimPatch,
    current_user: dict = Depends(require_role("EMPLOYEE"))
):

    # Step 1: Check whether claim exists
    claim = claims_db.get(claim_id)

    if claim is None:
        raise HTTPException(
            status_code=404,
            detail="Claim not found"
        )

    if claim.employee_id != current_user["user_id"]:
        raise HTTPException(
            status_code=403,
            detail="You cannot update another employee's claim"
        )
    # Step 2: Allow updates only for DRAFT claims
    if claim.status != "DRAFT":
        raise HTTPException(
            status_code=400,
            detail="Only DRAFT claims can be updated"
        )

    # Step 3: Check whether expenses were provided
    if "expenses" not in claim_data.model_fields_set:
        raise HTTPException(
            status_code=422,
            detail="Provide expenses to update"
        )

    if claim_data.expenses is None:
        raise HTTPException(
            status_code=422,
            detail="Expenses cannot be null"
        )

    # Step 4: Ensure the number of expenses is unchanged
    if len(claim_data.expenses) != len(claim.expenses):
        raise HTTPException(
            status_code=422,
            detail="PATCH must contain the same number of expenses"
        )

    # Step 5: Merge old and updated expense values
    updated_expenses = []

    try:
        for old_expense, new_expense in zip(
            claim.expenses,
            claim_data.expenses
        ):

            expense_data = old_expense.model_dump()

            changes = new_expense.model_dump(
                exclude_unset=True
            )

            if not changes:
                raise HTTPException(
                    status_code=422,
                    detail="Each expense must contain at least one field to update"
                )

            expense_data.update(changes)

            validated_expense = ExpenseCreate.model_validate(
                expense_data
            )

            updated_expenses.append(validated_expense)

    except ValidationError as error:
        raise HTTPException(
            status_code=422,
            detail=error.errors()
        )

    # Step 6: Recalculate total amount
    total_amount = calculate_claim_total(updated_expenses)

    # Step 7: Prepare response expenses
    expenses_response = [
        ExpenseResponse(
            category=expense.category,
            description=expense.description,
            amount=expense.amount
        )
        for expense in updated_expenses
    ]

    # Step 8: Create updated claim
    updated_claim = claim.model_copy(
        update={
            "total_amount": total_amount,
            "expenses": expenses_response
        }
    )

    # Step 9: Save updated claim
    claims_db[claim_id] = updated_claim

    return updated_claim


# DELETE /claims/{claim_id} - Delete an existing claim
@router.delete(
    "/{claim_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
async def delete_claim(
    claim_id: int,
    current_user: dict = Depends(require_role("EMPLOYEE"))
):
    # Step 1: Check whether claim exists
    claim = claims_db.get(claim_id)

    if claim is None:
        raise HTTPException(
            status_code=404,
            detail="Claim not found"
        )

    if claim.employee_id != current_user["user_id"]:
        raise HTTPException(
            status_code=403,
            detail="You cannot delete another employee's claim"
        )
    
    # Step 2: Allow deletion only for DRAFT claims
    if claim.status != "DRAFT":
        raise HTTPException(
            status_code=400,
            detail="Only DRAFT claims can be deleted"
        )

    # Step 3: Delete claim
    del claims_db[claim_id]

    return None


@router.post("/{claim_id}/submit", response_model=ClaimResponse)
async def submit_claim(
    claim_id: int,
    current_user: dict = Depends(require_role("EMPLOYEE"))
):
    claim = claims_db.get(claim_id)

    # Check whether claim exists
    if claim is None:
        raise HTTPException(
            status_code=404,
            detail="Claim not found"
        )

    # Check ownership
    if claim.employee_id != current_user["user_id"]:
        raise HTTPException(
            status_code=403,
            detail="You cannot submit another employee's claim"
        )

    # Only DRAFT claims can be submitted
    if claim.status != "DRAFT":
        raise HTTPException(
            status_code=400,
            detail="Only draft claims can be submitted"
        )

    # Update claim status
    updated_claim = claim.model_copy(
        update={"status": "SUBMITTED"}
    )

    claims_db[claim_id] = updated_claim
    # Notify all managers
    for user in users_db.values():
        if user["role"] == "MANAGER":
            await create_notification(
                recipient=user["email"],
                message=f"Claim {claim_id} has been submitted for review.",
                claim_id=claim_id
            )
    return updated_claim

#approve claim


@router.post("/{claim_id}/approve", response_model=ClaimResponse)
async def approve_claim(
    claim_id: int,
    current_user: dict = Depends(
        require_role("MANAGER", "FINANCE")
    )
):
    claim = claims_db.get(claim_id)

    if claim is None:
        raise HTTPException(
            status_code=404,
            detail="Claim not found"
        )

    role = current_user["role"]

    # Manager approval
    if role == "MANAGER":
        if claim.status != "SUBMITTED":
            raise HTTPException(
                status_code=400,
                detail="Only submitted claims can be approved by Manager"
            )

        if claim.total_amount <= 25000:
            new_status = "APPROVED"
        else:
            new_status = "MANAGER_APPROVED"

    # Finance approval
    elif role == "FINANCE":
        if claim.status != "MANAGER_APPROVED":
            raise HTTPException(
                status_code=400,
                detail="Only manager-approved claims can be approved by Finance"
            )

        new_status = "APPROVED"

    updated_claim = claim.model_copy(
        update={"status": new_status}
    )

    claims_db[claim_id] = updated_claim

    # Notify Finance when Manager approves a claim above ₹25,000
    if role == "MANAGER" and new_status == "MANAGER_APPROVED":
        for user in users_db.values():
            if user["role"] == "FINANCE":
                await create_notification(
                    recipient=user["email"],
                    message=f"Claim {claim_id} requires Finance approval.",
                    claim_id=claim_id
                )

    # Notify employee when claim reaches final approval
    if new_status == "APPROVED":
        employee = users_db.get(updated_claim.employee_id)

        if employee:
            await create_notification(
                recipient=employee["email"],
                message=f"Your claim {claim_id} has been approved.",
                claim_id=claim_id
            )

    return updated_claim



# Reject claim
@router.post("/{claim_id}/reject", response_model=ClaimResponse)
async def reject_claim(
    claim_id: int,
    current_user: dict = Depends(
        require_role("MANAGER", "FINANCE")
    )
):
    claim = claims_db.get(claim_id)

    if claim is None:
        raise HTTPException(
            status_code=404,
            detail="Claim not found"
        )

    role = current_user["role"]

    # Manager rejection
    if role == "MANAGER":
        if claim.status != "SUBMITTED":
            raise HTTPException(
                status_code=400,
                detail="Only submitted claims can be rejected by Manager"
            )

        new_status = "MANAGER_REJECTED"

    # Finance rejection
    else:
        if claim.status != "MANAGER_APPROVED":
            raise HTTPException(
                status_code=400,
                detail="Only manager-approved claims can be rejected by Finance"
            )

        new_status = "FINANCE_REJECTED"

    updated_claim = claim.model_copy(
        update={"status": new_status}
    )

    claims_db[claim_id] = updated_claim

    # Notify employee about rejection
    employee = users_db.get(updated_claim.employee_id)

    if employee:
        await create_notification(
            recipient=employee["email"],
            message=f"Your claim {claim_id} has been rejected.",
            claim_id=claim_id
        )

    return updated_claim

#approve to paid claim

@router.post("/{claim_id}/pay", response_model=ClaimResponse)
async def pay_claim(
    claim_id: int,
    current_user: dict = Depends(
        require_role("FINANCE")
    )
):
    claim = claims_db.get(claim_id)

    if claim is None:
        raise HTTPException(
            status_code=404,
            detail="Claim not found"
        )

    if claim.status != "APPROVED":
        raise HTTPException(
            status_code=400,
            detail="Only approved claims can be marked as paid"
        )

    updated_claim = claim.model_copy(
        update={"status": "PAID"}
    )

    claims_db[claim_id] = updated_claim

    # Notify employee about payment
    employee = users_db.get(updated_claim.employee_id)

    if employee:
        await create_notification(
            recipient=employee["email"],
            message=f"Your claim {claim_id} has been paid successfully.",
            claim_id=claim_id
        )

    return updated_claim


#receipt upload endpoint

@router.post("/{claim_id}/receipts", status_code=201)
async def add_receipt(
    claim_id: int,
    file: UploadFile = File(...),
    current_user: dict = Depends(require_role("EMPLOYEE"))
):
    # Check whether claim exists
    claim = claims_db.get(claim_id)

    if claim is None:
        raise HTTPException(
            status_code=404,
            detail="Claim not found"
        )

    # Check claim ownership
    if claim.employee_id != current_user["user_id"]:
        raise HTTPException(
            status_code=403,
            detail="You cannot upload receipts to another employee's claim"
        )

    # Receipts can only be added to draft claims
    if claim.status != "DRAFT":
        raise HTTPException(
            status_code=400,
            detail="Receipts can only be added to draft claims"
        )

    # Read uploaded file
    file_content = await file.read()

    if not file_content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty"
        )

    try:
        receipt = upload_receipt(
            claim_id=claim_id,
            filename=file.filename or "unknown",
            file_content=file_content
        )

    except DuplicateReceiptError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    return {
        "message": "Receipt uploaded successfully",
        "claim_id": claim_id,
        "filename": receipt["filename"],
        "file_hash": receipt["file_hash"]
    }

