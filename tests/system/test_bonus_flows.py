from fastapi.testclient import TestClient

from tests.helpers.order_service_stub import OrderServiceStub
from tests.helpers.orders import order_data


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
