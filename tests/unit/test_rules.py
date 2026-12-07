from decimal import Decimal

import pytest

from bonus_service import rules
from bonus_service.errors import BonusError


def test_u1_calculates_topup_for_cash_payment() -> None:
    assert rules.calculate_topup(Decimal("2000"), Decimal("0")) == Decimal("100")


@pytest.mark.parametrize(
    ("total_amount", "expected"),
    [("1399", "69"), ("1399.99", "69"), ("19", "0")],
)
def test_u2_rounds_topup_down(total_amount: str, expected: str) -> None:
    assert rules.calculate_topup(Decimal(total_amount), Decimal("0")) == Decimal(expected)


def test_u3_calculates_topup_only_for_cash_part() -> None:
    assert rules.calculate_topup(Decimal("2000"), Decimal("600")) == Decimal("70")


@pytest.mark.parametrize(
    ("balance", "amount"),
    [
        pytest.param("100", "101", id="insufficient"),
        pytest.param("0", "1", id="zero-balance"),
        pytest.param("-50", "1", id="negative-balance"),
    ],
)
def test_u7_rejects_insufficient_balance(balance: str, amount: str) -> None:
    with pytest.raises(BonusError) as error:
        rules.validate_withdrawal(
            balance=Decimal(balance),
            total_amount=Decimal("1000"),
            amount=Decimal(amount),
        )

    assert error.value.code == "INSUFFICIENT_BALANCE"


@pytest.mark.parametrize("amount", ["0", "-10"], ids=["zero", "negative"])
def test_u8_rejects_non_positive_amount(amount: str) -> None:
    with pytest.raises(BonusError) as error:
        rules.validate_withdrawal(
            balance=Decimal("500"),
            total_amount=Decimal("1000"),
            amount=Decimal(amount),
        )

    assert error.value.code == "INVALID_AMOUNT"
