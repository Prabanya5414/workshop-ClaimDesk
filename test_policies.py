from claims_domain.policies import EXPENSE_LIMITS
from decimal import Decimal


for category, limit in EXPENSE_LIMITS.items():
    print(f"{category}: ₹{limit}")
from claims_domain.policies import validate_expense
from claims_domain.exceptions import (
    ExpenseLimitExceededError,
    UnknownExpenseCategoryError
)

# Test 1: Valid expense
try:
    validate_expense("Travel", Decimal("12000.00"))
    print("Test 1: Travel expense approved!")

except ExpenseLimitExceededError as error:
    print(error)


# Test 2: Expense exceeds limit
try:
    validate_expense("Travel", Decimal("18000.00"))
    print("Test 2: Travel expense approved!")

except ExpenseLimitExceededError as error:
    print("Test 2:", error)


# Test 3: Unknown category
try:
    validate_expense("Shopping", Decimal("1000.00"))

except UnknownExpenseCategoryError as error:
    print("Test 3:", error)