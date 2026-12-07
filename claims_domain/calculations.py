from decimal import Decimal


def calculate_claim_total(expenses):
    if not expenses:
        raise ValueError("A claim must contain at least one expense.")

    total = sum(
        (expense.amount for expense in expenses),
        Decimal("0.00")
    )

    return total