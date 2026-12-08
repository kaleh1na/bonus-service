from dataclasses import dataclass
from decimal import Decimal

from bonus_service.errors import BonusError
from bonus_service.models import Operation, OperationKind
from bonus_service.order_client import OrderGateway
from bonus_service.repository import BonusRepository, RepositoryAccess
from bonus_service.rules import calculate_topup, validate_withdrawal


@dataclass(frozen=True)
class OperationResult:
    operation: Operation
    balance: Decimal
    replayed: bool = False


class BonusService:
    def __init__(self, repository: RepositoryAccess, order_client: OrderGateway) -> None:
        self.repository = repository
        self.order_client = order_client

    def get_balance(self, user_id: str) -> Decimal:
        with self.repository() as repository:
            return repository.get_balance(user_id)

    def apply(
        self,
        kind: OperationKind,
        operation_id: str,
        order_id: str,
        amount: Decimal = Decimal(0),
    ) -> OperationResult:
        with self.repository() as repository:
            existing = repository.get_operation(operation_id)
            if existing is not None:
                return replay(repository, existing)

        order = self.order_client.get_order(order_id)

        # Another request may have completed the operation during the HTTP call.
        with self.repository(write=True) as repository:
            existing = repository.get_operation(operation_id)
            if existing is not None:
                return replay(repository, existing)

            before = repository.get_balance(order.user_id)
            history = [
                operation
                for operation in repository.list_operations(order.user_id)
                if operation.order_id == order_id
            ]
            topup = next((operation for operation in history if operation.kind == "topup"), None)
            refund = next((operation for operation in history if operation.kind == "refund"), None)
            if kind in {"topup", "refund"}:
                previous = topup if kind == "topup" else refund
                if previous is not None:
                    return replay(repository, previous)

            if kind == "topup":
                if order.status != "PAID" or refund is not None:
                    raise BonusError("ORDER_NOT_PAID")
                amount = calculate_topup(order.total_amount, order.bonus_paid)
                after = before + amount
            elif kind == "withdrawal":
                withdrawn = sum(
                    (operation.amount for operation in history if operation.kind == "withdrawal"),
                    Decimal(0),
                )
                validate_withdrawal(
                    balance=before,
                    total_amount=order.total_amount,
                    amount=amount,
                    withdrawn=withdrawn,
                )
                after = before - amount
            else:
                if order.status != "RETURNED":
                    raise BonusError("ORDER_NOT_RETURNED")
                amount = topup.amount if topup is not None else Decimal(0)
                after = before - amount

            operation = Operation(operation_id, order_id, order.user_id, kind, amount)
            repository.save_operation(operation, after)
            return OperationResult(operation, after)


def replay(repository: BonusRepository, operation: Operation) -> OperationResult:
    return OperationResult(operation, repository.get_balance(operation.user_id), replayed=True)
