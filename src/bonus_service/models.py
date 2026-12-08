from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

OperationKind = Literal["topup", "withdrawal", "refund"]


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
    kind: OperationKind
    amount: Decimal
