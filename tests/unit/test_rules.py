from decimal import Decimal

import pytest

from bonus_service.errors import BonusError
from bonus_service.rules import validate_withdrawal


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
        validate_withdrawal(
            balance=Decimal(balance),
            total_amount=Decimal("1000"),
            amount=Decimal(amount),
        )

    assert error.value.code == "INSUFFICIENT_BALANCE"


@pytest.mark.parametrize("amount", ["0", "-10"], ids=["zero", "negative"])
def test_u8_rejects_non_positive_amount(amount: str) -> None:
    with pytest.raises(BonusError) as error:
        validate_withdrawal(
            balance=Decimal("500"),
            total_amount=Decimal("1000"),
            amount=Decimal(amount),
        )

    assert error.value.code == "INVALID_AMOUNT"
