from decimal import Decimal
from pydantic import BaseModel, EmailStr, Field, model_validator
from datetime import datetime, timezone
from claims_domain.policies import validate_expense
from claims_domain.exceptions import (
    ExpenseLimitExceededError,
    UnknownExpenseCategoryError
)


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

class Claim(BaseModel):
    claim_id: int = Field(gt=0)
    employee_id: int = Field(gt=0)
    manager_id: int = Field(gt=0)
    total_amount: Decimal = Field(gt=0)
    status: str = "DRAFT"   

class ExpenseLine(BaseModel):
    expense_id: int = Field(gt=0)
    claim_id: int = Field(gt=0)
    category: str
    description: str
    amount: Decimal = Field(gt=0)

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
            UnknownExpenseCategoryError
        ) as error:
            raise ValueError(str(error)) from error

        return self