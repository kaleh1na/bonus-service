from dataclasses import dataclass
from decimal import Decimal
from typing import Literal


@dataclass(frozen=True)
class Order:
    order_id: str
    user_id: str
    total_amount: Decimal
    bonus_paid: Decimal
    status: str


@dataclass(frozen=True)
class Operation:
    operation_id: str
    order_id: str
    user_id: str
    kind: Literal["topup", "withdrawal", "refund"]
    amount: Decimal
