from decimal import Decimal

from bonus_service.errors import BonusError
from bonus_service.models import Operation, Order


class InMemoryRepository:
    def __init__(self) -> None:
        self.balances: dict[str, Decimal] = {}
        self.operations: dict[str, Operation] = {}

    def get_balance(self, user_id: str) -> Decimal:
        return self.balances.get(user_id, Decimal("0"))

    def get_operation(self, operation_id: str) -> Operation | None:
        return self.operations.get(operation_id)

    def list_operations(self, user_id: str) -> list[Operation]:
        return [
            operation
            for operation in self.operations.values()
            if operation.user_id == user_id
        ]

    def save_operation(self, operation: Operation, balance: Decimal) -> None:
        if operation.operation_id in self.operations:
            raise ValueError(operation.operation_id)
        self.operations[operation.operation_id] = operation
        self.balances[operation.user_id] = balance


class FakeOrderClient:
    def __init__(self) -> None:
        self.orders: dict[str, Order] = {}
        self.requests: list[str] = []

    def get_order(self, order_id: str) -> Order:
        self.requests.append(order_id)
        if order_id not in self.orders:
            raise BonusError("ORDER_NOT_FOUND")
        return self.orders[order_id]
