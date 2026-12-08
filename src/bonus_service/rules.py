from decimal import ROUND_FLOOR, Decimal

from bonus_service.errors import BonusError


def calculate_topup(total_amount: Decimal, bonus_paid: Decimal) -> Decimal:
    cash_paid = total_amount - bonus_paid
    return (cash_paid * Decimal("0.05")).to_integral_value(rounding=ROUND_FLOOR)


def validate_withdrawal(
    *,
    balance: Decimal,
    total_amount: Decimal,
    amount: Decimal,
    withdrawn: Decimal = Decimal("0"),
) -> None:
    if not amount.is_finite() or amount <= 0:
        raise BonusError("INVALID_AMOUNT")
    if amount > balance:
        raise BonusError("INSUFFICIENT_BALANCE")
    if withdrawn + amount > total_amount * Decimal("0.30"):
        raise BonusError("LIMIT_EXCEEDED")
