import sqlite3
from contextlib import closing
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from bonus_service.app import create_app
from bonus_service.order_client import OrderClient
from tests.helpers.order_service_stub import OrderServiceStub
from tests.helpers.orders import order_data


def test_s1_persists_balance_and_topup_for_first_purchase(
    system_client: TestClient,
    order_service: OrderServiceStub,
    storage_path: Path,
) -> None:
    order_service.set_order("o1", order_data())

    topup = system_client.post(
        "/bonuses/topup", json={"operationId": "topup-o1", "orderId": "o1"}
    )
    balance = system_client.get("/users/u1/balance")

    assert topup.status_code == 201
    assert topup.json() == {
        "operationId": "topup-o1",
        "orderId": "o1",
        "amount": 100,
        "balance": 100,
    }
    assert balance.status_code == 200
    assert balance.json() == {"userId": "u1", "balance": 100}

    with closing(sqlite3.connect(storage_path)) as database:
        saved_balance = database.execute(
            "SELECT balance FROM balances WHERE user_id = ?", ("u1",)
        ).fetchone()
        operations = database.execute(
            "SELECT operation_id, order_id, user_id, kind, amount FROM operations"
        ).fetchall()
    assert saved_balance is not None
    assert Decimal(saved_balance[0]) == Decimal("100")
    assert len(operations) == 1
    assert operations[0][:4] == ("topup-o1", "o1", "u1", "topup")
    assert Decimal(operations[0][4]) == Decimal("100")


def test_s2_spends_bonuses_and_rewards_only_the_cash_part_of_second_order(
    system_client: TestClient,
    order_service: OrderServiceStub,
    storage_path: Path,
) -> None:
    order_service.set_order("o1", order_data())
    order_service.set_order("o2", order_data("o2", total_amount=400, status="CREATED"))

    first_topup = system_client.post(
        "/bonuses/topup", json={"operationId": "topup-o1", "orderId": "o1"}
    )
    assert first_topup.status_code == 201
    assert first_topup.json()["balance"] == 100

    withdrawal = system_client.post(
        "/bonuses/withdrawals",
        json={"operationId": "withdraw-o2", "orderId": "o2", "amount": 100},
    )
    assert withdrawal.status_code == 201
    assert withdrawal.json()["balance"] == 0

    order_service.set_order("o2", order_data("o2", total_amount=400, bonus_paid=100))
    second_topup = system_client.post(
        "/bonuses/topup", json={"operationId": "topup-o2", "orderId": "o2"}
    )
    assert second_topup.status_code == 201
    assert second_topup.json()["amount"] == 15
    assert second_topup.json()["balance"] == 15

    balance = system_client.get("/users/u1/balance")
    assert balance.status_code == 200
    assert balance.json() == {"userId": "u1", "balance": 15}

    with closing(sqlite3.connect(storage_path)) as database:
        saved_balance = database.execute(
            "SELECT balance FROM balances WHERE user_id = ?", ("u1",)
        ).fetchone()
        second_order_operations = database.execute(
            "SELECT kind, amount FROM operations WHERE order_id = ?", ("o2",)
        ).fetchall()
    assert saved_balance is not None
    assert Decimal(saved_balance[0]) == Decimal("15")
    assert {(kind, Decimal(amount)) for kind, amount in second_order_operations} == {
        ("topup", Decimal("15")),
        ("withdrawal", Decimal("100")),
    }


def test_s3_refund_blocks_spending_until_negative_balance_is_repaid(
    system_client: TestClient,
    order_service: OrderServiceStub,
) -> None:
    order_service.set_order("o1", order_data())
    order_service.set_order("o2", order_data("o2", total_amount=400, status="CREATED"))

    first_topup = system_client.post(
        "/bonuses/topup", json={"operationId": "topup-o1", "orderId": "o1"}
    )
    assert first_topup.status_code == 201
    assert first_topup.json()["amount"] == 100
    assert first_topup.json()["balance"] == 100

    withdrawal = system_client.post(
        "/bonuses/withdrawals",
        json={"operationId": "withdraw-o2", "orderId": "o2", "amount": 100},
    )
    assert withdrawal.status_code == 201
    assert withdrawal.json()["balance"] == 0

    order_service.set_order("o2", order_data("o2", total_amount=400, bonus_paid=100))
    second_topup = system_client.post(
        "/bonuses/topup", json={"operationId": "topup-o2", "orderId": "o2"}
    )
    assert second_topup.status_code == 201
    assert second_topup.json()["amount"] == 15
    assert second_topup.json()["balance"] == 15

    order_service.set_order("o1", order_data(status="RETURNED"))
    refund = system_client.post(
        "/bonuses/refunds", json={"operationId": "refund-o1", "orderId": "o1"}
    )
    assert refund.status_code == 200
    assert refund.json()["amount"] == 100
    assert refund.json()["balance"] == -85

    balance_after_refund = system_client.get("/users/u1/balance")
    assert balance_after_refund.status_code == 200
    assert balance_after_refund.json() == {"userId": "u1", "balance": -85}
    order_service.set_order("o4", order_data("o4", total_amount=1000, status="CREATED"))
    rejected = system_client.post(
        "/bonuses/withdrawals",
        json={"operationId": "withdraw-o4", "orderId": "o4", "amount": 10},
    )
    assert rejected.status_code == 422
    assert rejected.json()["code"] == "INSUFFICIENT_BALANCE"
    balance_after_rejection = system_client.get("/users/u1/balance")
    assert balance_after_rejection.status_code == 200
    assert balance_after_rejection.json() == balance_after_refund.json()

    order_service.set_order("o3", order_data("o3"))
    recovery = system_client.post(
        "/bonuses/topup", json={"operationId": "topup-o3", "orderId": "o3"}
    )
    assert recovery.status_code == 201
    assert recovery.json()["amount"] == 100
    assert recovery.json()["balance"] == 15

    balance = system_client.get("/users/u1/balance")
    assert balance.status_code == 200
    assert balance.json() == {"userId": "u1", "balance": 15}


@pytest.mark.parametrize(
    ("path", "order_id", "status_code", "error_code"),
    [
        ("topup", "created", 422, "ORDER_NOT_PAID"),
        ("refunds", "paid", 422, "ORDER_NOT_RETURNED"),
        ("topup", "missing", 404, "ORDER_NOT_FOUND"),
    ],
)
def test_s4_rejects_order_state_or_missing_order_without_changes(
    system_client: TestClient,
    order_service: OrderServiceStub,
    storage_path: Path,
    path: str,
    order_id: str,
    status_code: int,
    error_code: str,
) -> None:
    seed_balance(storage_path, 100)
    order_service.set_order("created", order_data("created", status="CREATED"))
    order_service.set_order("paid", order_data("paid"))

    rejected = system_client.post(
        f"/bonuses/{path}", json={"operationId": "op1", "orderId": order_id}
    )

    assert rejected.status_code == status_code
    assert rejected.json()["code"] == error_code
    assert system_client.get("/users/u1/balance").json() == {"userId": "u1", "balance": 100}
    assert stored_operations(storage_path) == []


def test_s5_replays_completed_operations_after_restart(
    order_service: OrderServiceStub, storage_path: Path
) -> None:
    order_service.set_order("o1", order_data(bonus_paid=600))
    order_service.set_order("o2", order_data("o2", total_amount=1000, status="CREATED"))
    topup = {"operationId": "topup-o1", "orderId": "o1"}
    withdrawal = {"operationId": "withdraw-o2", "orderId": "o2", "amount": 300}
    refund = {"operationId": "refund-o1", "orderId": "o1"}
    app_options = {"storage_path": storage_path, "order_service_url": order_service.base_url}

    with TestClient(create_app(**app_options)) as client:
        seed_balance(storage_path, 500)
        response = client.post("/bonuses/topup", json=topup)
        assert response.status_code == 201
        assert response.json()["balance"] == 570
        response = client.post("/bonuses/withdrawals", json=withdrawal)
        assert response.status_code == 201
        assert response.json()["balance"] == 270
        order_service.set_order("o1", order_data(bonus_paid=600, status="RETURNED"))
        response = client.post("/bonuses/refunds", json=refund)
        assert response.status_code == 200
        assert response.json()["balance"] == 200

    expected_operations = [
        ("refund-o1", "o1", "refund", Decimal("70")),
        ("topup-o1", "o1", "topup", Decimal("70")),
        ("withdraw-o2", "o2", "withdrawal", Decimal("300")),
    ]
    assert stored_operations(storage_path) == expected_operations

    with TestClient(create_app(**app_options)) as client:
        for path, request in [("topup", topup), ("withdrawals", withdrawal), ("refunds", refund)]:
            repeated = client.post(f"/bonuses/{path}", json=request)
            assert repeated.status_code == 200
            assert repeated.json()["operationId"] == request["operationId"]
        assert client.get("/users/u1/balance").json() == {"userId": "u1", "balance": 200}
    assert stored_operations(storage_path) == expected_operations


@pytest.mark.parametrize(
    ("status_code", "delay"), [(500, 0), (200, 1)], ids=["http-500", "timeout"]
)
def test_s6_retries_failed_order_request_with_same_operation_id(
    order_service: OrderServiceStub, storage_path: Path, status_code: int, delay: float
) -> None:
    request = {"operationId": "topup-o1", "orderId": "o1"}
    order_service.set_order("o1", order_data(), status_code=status_code, delay=delay)
    gateway = OrderClient(order_service.base_url, timeout=0.5)
    app = create_app(storage_path=storage_path, order_client=gateway)

    with TestClient(app) as client:
        seed_balance(storage_path, 100)
        failed = client.post("/bonuses/topup", json=request)
        assert failed.status_code == 503
        assert failed.json()["code"] == "ORDER_UNAVAILABLE"
        assert client.get("/users/u1/balance").json() == {"userId": "u1", "balance": 100}
        assert stored_operations(storage_path) == []

        order_service.set_order("o1", order_data())
        recovered = client.post("/bonuses/topup", json=request)
        repeated = client.post("/bonuses/topup", json=request)
        assert client.get("/users/u1/balance").json() == {"userId": "u1", "balance": 200}

    assert recovered.status_code == 201
    assert recovered.json()["balance"] == 200
    assert repeated.status_code == 200
    assert repeated.json() == recovered.json()
    assert stored_operations(storage_path) == [("topup-o1", "o1", "topup", Decimal("100"))]


def seed_balance(storage_path: Path, balance: int) -> None:
    with closing(sqlite3.connect(storage_path)) as database, database:
        database.execute("INSERT INTO balances (user_id, balance) VALUES (?, ?)", ("u1", balance))


def stored_operations(storage_path: Path) -> list[tuple[str, str, str, Decimal]]:
    with closing(sqlite3.connect(storage_path)) as database:
        rows = database.execute(
            "SELECT operation_id, order_id, kind, amount FROM operations ORDER BY operation_id"
        ).fetchall()
    return [(operation_id, order_id, kind, Decimal(amount)) for operation_id, order_id, kind, amount in rows]
