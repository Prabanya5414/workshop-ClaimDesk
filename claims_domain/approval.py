from decimal import Decimal

FINANCE_APPROVAL_THRESHOLD = Decimal("25000.00")


def requires_finance_approval(total_amount: Decimal) -> bool:

    return total_amount > FINANCE_APPROVAL_THRESHOLD
