from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from claims_domain.policies import validate_expense
from claims_domain.exceptions import (
    ExpenseLimitExceededError,
    InvalidExpenseAmountError,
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
            InvalidExpenseAmountError,
            UnknownExpenseCategoryError,
        ) as error:
            raise ValueError(str(error)) from error

        return self


class ClaimCreate(BaseModel):
    expenses: list[ExpenseCreate] = Field(min_length=1)


class ClaimUpdate(BaseModel):
    expenses: list[ExpenseCreate] = Field(min_length=1)


class ExpenseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    expense_id: int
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
    model_config = ConfigDict(from_attributes=True)

    claim_id: int
    employee_id: int
    total_amount: Decimal
    status: str
    expenses: list[ExpenseResponse]
    created_at: datetime
    review_reason: str | None = None


class BudgetUpdate(BaseModel):
    limit_amount: Decimal = Field(ge=0, max_digits=12, decimal_places=2)


class BudgetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    budget_id: int
    department: str
    period_start: date
    limit_amount: Decimal
    reserved_amount: Decimal
    spent_amount: Decimal


class ClaimReviewRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=500)

    @model_validator(mode="after")
    def reason_must_not_be_blank(self):
        self.reason = self.reason.strip()
        if not self.reason:
            raise ValueError("A review reason is required")
        return self
