from decimal import Decimal

EXPENSE_LIMITS = {
    "Travel": Decimal("15000.00"),
    "Food": Decimal("3000.00"),
    "Accommodation": Decimal("10000.00"),
    "Office Supplies": Decimal("5000.00"),
}
from claims_domain.exceptions import (
    ExpenseLimitExceededError,
    InvalidExpenseAmountError,
    UnknownExpenseCategoryError
)


def validate_expense(category: str, amount: Decimal):
    if amount <= 0 or amount % Decimal("0.01") != 0:
        raise InvalidExpenseAmountError(
            "Expense amount must be positive and have at most two decimal places."
        )

    if category not in EXPENSE_LIMITS:
        raise UnknownExpenseCategoryError(
            f"Unknown expense category: {category}"
        )

    limit = EXPENSE_LIMITS[category]

    if amount > limit:
        raise ExpenseLimitExceededError(
            f"{category} expense exceeds the limit. "
            f"Maximum allowed: ₹{limit}, Submitted: ₹{amount}"
        )

    return True