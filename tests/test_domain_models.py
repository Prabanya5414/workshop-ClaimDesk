from decimal import Decimal

import pytest
from pydantic import ValidationError

from claims_domain.exceptions import InvalidClaimStatusError
from claims_domain.models import Claim, ExpenseLine
from claims_domain.workflow import ClaimStatus, validate_transition


def build_expense(amount="125.50"):
    return ExpenseLine(
        expense_id=1,
        claim_id=10,
        category="Food",
        description="Team lunch",
        amount=Decimal(amount),
    )


def test_claim_total_is_calculated_from_expenses():
    claim = Claim(
        claim_id=10,
        employee_id=20,
        manager_id=30,
        expenses=[
            build_expense("125.50"),
            ExpenseLine(
                expense_id=2,
                claim_id=10,
                category="Food",
                description="Coffee",
                amount=Decimal("10.00"),
            ),
        ],
    )

    assert claim.total_amount == Decimal("135.50")


def test_claim_rejects_manually_supplied_total():
    with pytest.raises(ValidationError):
        Claim(
            claim_id=10,
            employee_id=20,
            manager_id=30,
            expenses=[build_expense()],
            total_amount=Decimal("999.99"),
        )


def test_expense_rejects_fractional_cents():
    with pytest.raises(ValidationError):
        build_expense("1.001")


def test_invalid_claim_transition_raises_domain_exception():
    with pytest.raises(InvalidClaimStatusError):
        validate_transition(ClaimStatus.DRAFT, ClaimStatus.PAID)


def test_returned_claim_can_be_resubmitted():
    assert validate_transition(
        ClaimStatus.RETURNED,
        ClaimStatus.SUBMITTED,
    )
