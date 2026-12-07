import pytest

from bonus_service.errors import OrderContractError
from bonus_service.order_client import OrderClient
from tests.helpers.order_service_stub import OrderServiceStub
from tests.helpers.orders import order_data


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
