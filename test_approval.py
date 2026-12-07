from decimal import Decimal

from claims_domain.approval import requires_finance_approval


test_amounts = [
    Decimal("10000.00"),
    Decimal("25000.00"),
    Decimal("25001.00"),
    Decimal("50000.00")
]

for amount in test_amounts:

    result = requires_finance_approval(amount)

    if result:
        print(f"₹{amount}: Manager + Finance approval required")

    else:
        print(f"₹{amount}: Manager approval sufficient")