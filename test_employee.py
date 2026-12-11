from pydantic import ValidationError
from claims_domain.models import Employee, Manager, Finance, Claim, ExpenseLine, Receipt
from decimal import Decimal
from claims_domain.policies import EXPENSE_LIMITS


try:
    employee = Employee(
        employee_id=101,
        name="Arun",
        email="arun@example.com",
        department="IT"
    )
    manager = Manager(
        manager_id=201,
        name="Priya",
        email="priya@example.com"
    )

    finance = Finance(
        finance_id=301,
        name="Arun",
        email="arun@example.com"
    )

    claim = Claim(
        claim_id=1001,
        employee_id=101,
        manager_id=201,
        expenses=[
            ExpenseLine(
                expense_id=501,
                claim_id=1001,
                category="Travel",
                description="Train ticket",
                amount=Decimal("10000.00")
            ),
            ExpenseLine(
                expense_id=502,
                claim_id=1001,
                category="Accommodation",
                description="Hotel",
                amount=Decimal("10000.00")
            ),
            ExpenseLine(
                expense_id=503,
                claim_id=1001,
                category="Office Supplies",
                description="Office materials",
                amount=Decimal("5000.00")
            ),
            ExpenseLine(
                expense_id=504,
                claim_id=1001,
                category="Food",
                description="Meals",
                amount=Decimal("3000.00")
            ),
        ]
    )
    
    expense = ExpenseLine(
        expense_id=501,
        claim_id=1001,
        category="Travel",
        description="Train ticket",
        amount=Decimal("10000.00")
    )

    receipt = Receipt(
        receipt_id=701,
        expense_id=501,
        file_name="train_ticket.pdf",
        file_hash="abc123xyz"
    )

    print("Employee:", employee)
    print("Manager:", manager)
    print("Finance:", finance)
    print("Claim:", claim)
    print("Expense:", expense)
    print("Receipt:", receipt)
    print("Valid expense:", expense)

except ValidationError as error:
    print("Validation failed!")
    print(error)    