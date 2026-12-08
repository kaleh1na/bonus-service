from contextlib import AbstractContextManager
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal, Protocol

from bonus_service.errors import BonusError
from bonus_service.models import Operation, Order
from bonus_service.order_client import OrderGateway
from bonus_service.repository import BonusRepository
from bonus_service.rules import calculate_topup, validate_withdrawal

OperationKind = Literal["topup", "withdrawal", "refund"]


class RepositoryAccess(Protocol):
    """Open a repository context that serializes changes when write is true."""

    def __call__(
        self, *, write: bool = False
    ) -> AbstractContextManager[BonusRepository]: ...


@dataclass(frozen=True)
class OperationResult:
    operation: Operation
    balance: Decimal
    replayed: bool = False


class BonusService:
    def __init__(self, open_repository: RepositoryAccess, order_client: OrderGateway) -> None:
        self.open_repository = open_repository
        self.order_client = order_client

    def get_balance(self, user_id: str) -> Decimal:
        with self.open_repository() as repository:
            return repository.get_balance(user_id)

    def apply(
        self,
        kind: OperationKind,
        operation_id: str,
        order_id: str,
        amount: Decimal = Decimal(0),
    ) -> OperationResult:
        with self.open_repository() as repository:
            existing = repository.get_operation(operation_id)
            if existing is not None:
                return _replay(repository, existing)

        order = self.order_client.get_order(order_id)

        with self.open_repository(write=True) as repository:
            # Another request may have completed the operation during the HTTP call.
            existing = repository.get_operation(operation_id)
            if existing is not None:
                return _replay(repository, existing)
            return _apply_to_order(repository, order, kind, operation_id, amount)


def _apply_to_order(
    repository: BonusRepository,
    order: Order,
    kind: OperationKind,
    operation_id: str,
    amount: Decimal,
) -> OperationResult:
    balance = repository.get_balance(order.user_id)
    history = [
        operation
        for operation in repository.list_operations(order.user_id)
        if operation.order_id == order.order_id
    ]
    topup = next((operation for operation in history if operation.kind == "topup"), None)
    refund = next((operation for operation in history if operation.kind == "refund"), None)

    if kind == "topup":
        if topup is not None:
            return _replay(repository, topup)
        if order.status != "PAID" or refund is not None:
            raise BonusError("ORDER_NOT_PAID")
        amount = calculate_topup(order.total_amount, order.bonus_paid)
        new_balance = balance + amount
    elif kind == "withdrawal":
        withdrawn = sum(
            (operation.amount for operation in history if operation.kind == "withdrawal"),
            Decimal(0),
        )
        validate_withdrawal(
            balance=balance, total_amount=order.total_amount, amount=amount, withdrawn=withdrawn
        )
        new_balance = balance - amount
    else:
        if refund is not None:
            return _replay(repository, refund)
        if order.status != "RETURNED":
            raise BonusError("ORDER_NOT_RETURNED")
        amount = topup.amount if topup is not None else Decimal(0)
        new_balance = balance - amount

    operation = Operation(operation_id, order.order_id, order.user_id, kind, amount)
    repository.save_operation(operation, new_balance)
    return OperationResult(operation, new_balance)


def _replay(repository: BonusRepository, operation: Operation) -> OperationResult:
    return OperationResult(operation, repository.get_balance(operation.user_id), replayed=True)
