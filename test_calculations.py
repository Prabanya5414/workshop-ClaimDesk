from decimal import Decimal
from claims_domain.calculations import calculate_claim_total
from claims_domain.models import ExpenseLine

expenses = [
    ExpenseLine(
        expense_id=1,
        claim_id=101,
        category="Travel",
        description="Taxi",
        amount=Decimal("5000.00")
    ),
    ExpenseLine(
        expense_id=2,
        claim_id=101,
        category="Food",
        description="Lunch",
        amount=Decimal("1500.00")
    ),
    ExpenseLine(
        expense_id=3,
        claim_id=101,
        category="Accommodation",
        description="Hotel",
        amount=Decimal("8000.00")
    )
]

total = calculate_claim_total(expenses)

print("Claim Total:", total)