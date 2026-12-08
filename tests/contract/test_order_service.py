from decimal import Decimal

import pytest

from bonus_service.errors import BonusError, OrderContractError
from bonus_service.models import Order
from bonus_service.order_client import OrderClient
from tests.helpers.order_service_stub import OrderServiceStub
from tests.helpers.orders import order_data


def test_c1_reads_paid_order_with_bonus_part(
    order_service: OrderServiceStub,
    order_client: OrderClient,
    order_payload: dict[str, object],
) -> None:
    order_service.set_order("o1", order_payload)

    order = order_client.get_order("o1")

    assert order == Order("o1", "u1", Decimal("2000"), Decimal("600"), "PAID")
    assert isinstance(order.total_amount, Decimal)
    assert isinstance(order.bonus_paid, Decimal)
    assert order_service.requests == [("GET", "/orders/o1")]


def test_c2_reads_zero_bonus_paid_as_number(
    order_service: OrderServiceStub, order_client: OrderClient
) -> None:
    order_service.set_order("o2", order_data("o2", total_amount=1000))

    order = order_client.get_order("o2")

    assert order.bonus_paid is not None
    assert isinstance(order.bonus_paid, Decimal)
    assert order.bonus_paid == Decimal("0")
    assert order.total_amount == Decimal("1000")
    assert order_service.requests == [("GET", "/orders/o2")]


def test_c3_reads_returned_status(
    order_service: OrderServiceStub,
    order_client: OrderClient,
    order_payload: dict[str, object],
) -> None:
    order_payload["status"] = "RETURNED"
    order_service.set_order("o1", order_payload)

    order = order_client.get_order("o1")

    assert order == Order("o1", "u1", Decimal("2000"), Decimal("600"), "RETURNED")
    assert order_service.requests == [("GET", "/orders/o1")]


def test_c4_reads_created_order(
    order_service: OrderServiceStub, order_client: OrderClient
) -> None:
    order_service.set_order("o3", order_data("o3", total_amount=1000, status="CREATED"))

    assert order_client.get_order("o3") == Order(
        "o3", "u1", Decimal("1000"), Decimal("0"), "CREATED"
    )
    assert order_service.requests == [("GET", "/orders/o3")]


def test_c5_reports_order_not_found(
    order_service: OrderServiceStub, order_client: OrderClient
) -> None:
    with pytest.raises(BonusError) as error:
        order_client.get_order("o9")

    assert error.value.code == "ORDER_NOT_FOUND"
    assert order_service.requests == [("GET", "/orders/o9")]


@pytest.mark.parametrize(
    ("field", "value"),
    [("status", 123), ("totalAmount", "2000"), ("bonusPaid", True)],
)
def test_c6_rejects_invalid_field_type(
    order_service: OrderServiceStub,
    order_client: OrderClient,
    order_payload: dict[str, object],
    field: str,
    value: object,
) -> None:
    order_payload[field] = value
    order_service.set_order("o1", order_payload)

    with pytest.raises(OrderContractError) as error:
        order_client.get_order("o1")

    assert error.value.field == field
    assert order_service.requests == [("GET", "/orders/o1")]


@pytest.mark.parametrize(
    "field", ["orderId", "userId", "totalAmount", "bonusPaid", "status"]
)
def test_c7_rejects_missing_required_field(
    order_service: OrderServiceStub,
    order_client: OrderClient,
    order_payload: dict[str, object],
    field: str,
) -> None:
    del order_payload[field]
    order_service.set_order("o1", order_payload)

    with pytest.raises(OrderContractError) as error:
        order_client.get_order("o1")

    assert error.value.field == field
    assert order_service.requests == [("GET", "/orders/o1")]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        pytest.param("totalAmount", -1, id="negative-total"),
        pytest.param("bonusPaid", -1, id="negative-bonus-paid"),
        pytest.param("bonusPaid", 1001, id="bonus-paid-over-total"),
        pytest.param("status", "UNKNOWN", id="unknown-status"),
    ],
)
def test_c8_rejects_values_outside_the_contract(
    order_service: OrderServiceStub,
    order_client: OrderClient,
    field: str,
    value: object,
) -> None:
    payload = order_data(total_amount=1000)
    payload[field] = value
    order_service.set_order("o1", payload)

    with pytest.raises(OrderContractError) as error:
        order_client.get_order("o1")

    assert error.value.field == field
    assert order_service.requests == [("GET", "/orders/o1")]
