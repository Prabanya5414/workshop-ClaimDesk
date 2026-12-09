from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, model_validator

from claims_domain.policies import validate_expense
from claims_domain.exceptions import (
    ExpenseLimitExceededError,
    UnknownExpenseCategoryError,
)


class ExpenseCreate(BaseModel):
    category: str
    description: str = Field(min_length=2)
    amount: Decimal = Field(gt=0)

    @model_validator(mode="after")
    def check_expense_limit(self):
        try:
            validate_expense(self.category, self.amount)
        except (
            ExpenseLimitExceededError,
            UnknownExpenseCategoryError,
        ) as error:
            raise ValueError(str(error)) from error

        return self


class ClaimCreate(BaseModel):
    expenses: list[ExpenseCreate] = Field(min_length=1)


class ClaimUpdate(BaseModel):
    expenses: list[ExpenseCreate] = Field(min_length=1)


class ExpenseResponse(BaseModel):
    category: str
    description: str
    amount: Decimal

class ExpenseUpdate(BaseModel):
    category: str | None = None
    description: str | None = Field(default=None, min_length=2)
    amount: Decimal | None = Field(default=None, gt=0)



class ClaimPatch(BaseModel):
    expenses: list[ExpenseUpdate] | None = Field(
        default=None,
        min_length=1
    )


class ClaimResponse(BaseModel):
    claim_id: int
    employee_id: int
    total_amount: Decimal
    status: str
    expenses: list[ExpenseResponse]
    created_at: datetime