from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from bonus_service.models import Operation, Order
from tests.helpers.fakes import FakeOrderClient, InMemoryRepository


@pytest.mark.parametrize(("user_id", "expected_balance"), [("u1", 100), ("u2", 0)])
def test_a1_returns_balance_without_changing_data(
    api_client: TestClient,
    memory_repository: InMemoryRepository,
    fake_order_client: FakeOrderClient,
    user_id: str,
    expected_balance: int,
) -> None:
    operation = Operation("topup-o1", "o1", "u1", "topup", Decimal("100"))
    memory_repository.save_operation(operation, Decimal("100"))
    balances_before = memory_repository.balances.copy()
    operations_before = memory_repository.operations.copy()

    response = api_client.get(f"/users/{user_id}/balance")

    assert response.status_code == 200
    assert response.json() == {"userId": user_id, "balance": expected_balance}
    assert memory_repository.get_balance("u1") == Decimal("100")
    assert memory_repository.get_balance("u2") == Decimal("0")
    assert memory_repository.list_operations("u1") == [operation]
    assert memory_repository.list_operations("u2") == []
    assert memory_repository.balances == balances_before
    assert memory_repository.operations == operations_before
    assert fake_order_client.requests == []


def test_a4_refund_can_make_balance_negative(
    api_client: TestClient,
    memory_repository: InMemoryRepository,
    fake_order_client: FakeOrderClient,
) -> None:
    memory_repository.save_operation(
        Operation("topup-o1", "o1", "u1", "topup", Decimal("100")),
        Decimal("100"),
    )
    memory_repository.save_operation(
        Operation("withdraw-o2", "o2", "u1", "withdrawal", Decimal("100")),
        Decimal("0"),
    )
    fake_order_client.orders["o1"] = Order(
        "o1", "u1", Decimal("2000"), Decimal("0"), "RETURNED"
    )

    response = api_client.post(
        "/bonuses/refunds", json={"operationId": "refund-o1", "orderId": "o1"}
    )

    assert response.status_code == 200
    assert response.json() == {
        "operationId": "refund-o1",
        "orderId": "o1",
        "amount": 100,
        "balance": -100,
    }
    assert memory_repository.get_balance("u1") == Decimal("-100")
    assert memory_repository.get_operation("refund-o1") == Operation(
        "refund-o1", "o1", "u1", "refund", Decimal("100")
    )
    assert len(memory_repository.list_operations("u1")) == 3
