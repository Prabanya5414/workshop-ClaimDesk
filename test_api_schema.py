
from pydantic import ValidationError
from app.schemas.claim import ClaimCreate

# Test 1: Expense amount exceeds category limit
try:
    ClaimCreate(
        expenses=[
            {
                "category": "Travel",
                "description": "Flight booking",
                "amount": "18000.00",
            }
        ]
    )
except ValidationError as error:
    print("Test 1: Expense limit validation works!")
    print(error.errors()[0]["msg"])


# Test 2: Unknown expense category
try:
    ClaimCreate(
        expenses=[
            {
                "category": "Shopping",
                "description": "Shopping expenses",
                "amount": "1000.00",
            }
        ]
    )
except ValidationError as error:
    print("\nTest 2: Category validation works!")
    print(error.errors()[0]["msg"])


# Test 3: Empty expenses
try:
    ClaimCreate(expenses=[])
except ValidationError as error:
    print("\nTest 3: Empty claim validation works!")
    print(error.errors()[0]["msg"])
