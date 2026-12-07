from decimal import Decimal


def validate_withdrawal(
    *,
    balance: Decimal,
    total_amount: Decimal,
    amount: Decimal,
    withdrawn: Decimal = Decimal("0"),
) -> None:
    raise NotImplementedError
