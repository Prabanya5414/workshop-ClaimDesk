from decimal import Decimal
from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    computed_field,
    model_validator,
)
from datetime import datetime, timezone
from claims_domain.policies import validate_expense
from claims_domain.exceptions import (
    ExpenseLimitExceededError,
    InvalidExpenseAmountError,
    UnknownExpenseCategoryError
)
from claims_domain.workflow import ClaimStatus


class Employee(BaseModel):
    employee_id: int = Field(gt=0)
    name: str = Field(min_length=2, max_length=50)
    email: EmailStr
    department: str


class Manager(BaseModel):
    manager_id: int = Field(gt=0)
    name: str = Field(min_length=2, max_length=50)
    email: EmailStr


class Finance(BaseModel):
    finance_id: int = Field(gt=0)
    name: str = Field(min_length=2, max_length=50)
    email: EmailStr

class Receipt(BaseModel):
    receipt_id: int = Field(gt=0)
    expense_id: int = Field(gt=0)
    file_name: str
    file_hash: str
    uploaded_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

class ExpenseLine(BaseModel):
    expense_id: int = Field(gt=0)
    claim_id: int = Field(gt=0)
    category: str
    description: str
    amount: Decimal = Field(gt=0)

    @model_validator(mode="after")
    def check_expense_limit(self):
        try:
            validate_expense(self.category, self.amount)

        except (
            ExpenseLimitExceededError,
            InvalidExpenseAmountError,
            UnknownExpenseCategoryError
        ) as error:
            raise ValueError(str(error)) from error

        return self


class Claim(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claim_id: int = Field(gt=0)
    employee_id: int = Field(gt=0)
    manager_id: int = Field(gt=0)
    expenses: list[ExpenseLine] = Field(min_length=1)
    status: ClaimStatus = ClaimStatus.DRAFT
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    @model_validator(mode="after")
    def expenses_belong_to_claim(self):
        if any(expense.claim_id != self.claim_id for expense in self.expenses):
            raise ValueError("Every expense line must belong to this claim")
        return self

    @computed_field
    @property
    def total_amount(self) -> Decimal:
        return sum(
            (expense.amount for expense in self.expenses),
            Decimal("0.00")
        )