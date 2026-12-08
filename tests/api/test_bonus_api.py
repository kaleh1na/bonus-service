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


def test_a2_tops_up_only_for_cash_part_of_paid_order(
    api_client: TestClient,
    memory_repository: InMemoryRepository,
    fake_order_client: FakeOrderClient,
) -> None:
    memory_repository.save_operation(
        Operation("seed", "seed-order", "u1", "topup", Decimal("100")),
        Decimal("100"),
    )
    fake_order_client.orders["o1"] = Order(
        "o1", "u1", Decimal("2000"), Decimal("600"), "PAID"
    )

    response = api_client.post(
        "/bonuses/topup", json={"operationId": "topup-o1", "orderId": "o1"}
    )

    assert response.status_code == 201
    assert response.json() == {
        "operationId": "topup-o1",
        "orderId": "o1",
        "amount": 70,
        "balance": 170,
    }
    assert memory_repository.get_balance("u1") == Decimal("170")
    assert memory_repository.get_operation("topup-o1") == Operation(
        "topup-o1", "o1", "u1", "topup", Decimal("70")
    )
    assert len(memory_repository.list_operations("u1")) == 2
    assert fake_order_client.requests == ["o1"]


def test_a3_withdraws_bonuses_and_saves_operation(
    api_client: TestClient,
    memory_repository: InMemoryRepository,
    fake_order_client: FakeOrderClient,
) -> None:
    memory_repository.save_operation(
        Operation("seed", "seed-order", "u1", "topup", Decimal("500")),
        Decimal("500"),
    )
    fake_order_client.orders["o2"] = Order(
        "o2", "u1", Decimal("1000"), Decimal("0"), "CREATED"
    )

    response = api_client.post(
        "/bonuses/withdrawals",
        json={"operationId": "withdraw-o2", "orderId": "o2", "amount": 300},
    )

    assert response.status_code == 201
    assert response.json() == {
        "operationId": "withdraw-o2", "orderId": "o2", "amount": 300, "balance": 200
    }
    assert memory_repository.get_balance("u1") == Decimal("200")
    assert memory_repository.get_operation("withdraw-o2") == Operation(
        "withdraw-o2", "o2", "u1", "withdrawal", Decimal("300")
    )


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


@pytest.mark.parametrize(
    ("balance", "withdrawn", "amount", "code"),
    [
        (500, 0, 301, "LIMIT_EXCEEDED"),
        (100, 0, 101, "INSUFFICIENT_BALANCE"),
        (500, 0, 0, "INVALID_AMOUNT"),
        (500, 0, -10, "INVALID_AMOUNT"),
        (500, 200, 101, "LIMIT_EXCEEDED"),
    ],
)
def test_a5_rejects_invalid_withdrawal_without_writing(
    api_client: TestClient,
    memory_repository: InMemoryRepository,
    fake_order_client: FakeOrderClient,
    balance: int,
    withdrawn: int,
    amount: int,
    code: str,
) -> None:
    memory_repository.save_operation(
        Operation("seed", "seed-order", "u1", "topup", Decimal(balance + withdrawn)),
        Decimal(balance + withdrawn),
    )
    if withdrawn:
        memory_repository.save_operation(
            Operation("previous", "o2", "u1", "withdrawal", Decimal(withdrawn)),
            Decimal(balance),
        )
    fake_order_client.orders["o2"] = Order(
        "o2", "u1", Decimal("1000"), Decimal("0"), "CREATED"
    )
    original_balances = memory_repository.balances.copy()
    original_operations = memory_repository.operations.copy()

    response = api_client.post(
        "/bonuses/withdrawals",
        json={"operationId": "withdraw-o2", "orderId": "o2", "amount": amount},
    )

    assert response.status_code == 422
    assert response.json()["code"] == code
    assert memory_repository.balances == original_balances
    assert memory_repository.operations == original_operations


@pytest.mark.parametrize(
    ("path", "expected_amount", "expected_balance", "first_status"),
    [
        ("topup", 70, 170, 201),
        ("withdrawals", 300, 200, 201),
        ("refunds", 100, -100, 200),
    ],
)
def test_a6_replays_success_without_changing_balance_or_operations(
    api_client: TestClient,
    memory_repository: InMemoryRepository,
    fake_order_client: FakeOrderClient,
    path: str,
    expected_amount: int,
    expected_balance: int,
    first_status: int,
) -> None:
    request: dict[str, str | int] = {"operationId": "op1", "orderId": "o1"}
    if path == "topup":
        initial = Operation("seed", "seed-order", "u1", "topup", Decimal("100"))
        order = Order("o1", "u1", Decimal("2000"), Decimal("600"), "PAID")
    elif path == "withdrawals":
        initial = Operation("seed", "seed-order", "u1", "topup", Decimal("500"))
        order = Order("o1", "u1", Decimal("1000"), Decimal("0"), "CREATED")
        request["amount"] = 300
    else:
        initial = Operation("seed", "o1", "u1", "topup", Decimal("100"))
        order = Order("o1", "u1", Decimal("2000"), Decimal("0"), "RETURNED")

    memory_repository.save_operation(initial, initial.amount)
    if path == "refunds":
        spent = Operation("spent", "o2", "u1", "withdrawal", Decimal("100"))
        memory_repository.save_operation(spent, Decimal("0"))
    fake_order_client.orders["o1"] = order
    url = f"/bonuses/{path}"
    expected = {
        "operationId": "op1",
        "orderId": "o1",
        "amount": expected_amount,
        "balance": expected_balance,
    }

    first_response = api_client.post(url, json=request)

    assert first_response.status_code == first_status
    assert first_response.json() == expected
    assert memory_repository.get_operation("op1") is not None
    operations_before_repeat = memory_repository.operations.copy()

    repeated = api_client.post(url, json=request)
    balance = api_client.get("/users/u1/balance")

    assert repeated.status_code == 200
    assert repeated.json() == expected
    assert balance.status_code == 200
    assert balance.json() == {"userId": "u1", "balance": expected_balance}
    assert memory_repository.operations == operations_before_repeat
