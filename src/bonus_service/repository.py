from decimal import Decimal
from typing import Protocol

from bonus_service.models import Operation


class BonusRepository(Protocol):
    def get_balance(self, user_id: str) -> Decimal: ...

    def get_operation(self, operation_id: str) -> Operation | None: ...

    def list_operations(self, user_id: str) -> list[Operation]: ...

    def save_operation(self, operation: Operation, balance: Decimal) -> None: ...
