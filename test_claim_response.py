from datetime import datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, status

from app.schemas.claim import ClaimCreate, ClaimResponse

claim = ClaimResponse(
    claim_id=101,
    employee_id=1,
    total_amount=Decimal("3000.00"),
    status="DRAFT",
    expenses=[
        {
            "category": "Travel",
            "description": "Client visit",
            "amount": Decimal("2500.00"),
        },
        {
            "category": "Food",
            "description": "Client lunch",
            "amount": Decimal("500.00"),
        },
    ],
    created_at=datetime.now(timezone.utc),
)

print("Claim response schema validated successfully!")
print(claim.model_dump())

router = APIRouter(
    prefix="/claims",
    tags=["Claims"]
)
