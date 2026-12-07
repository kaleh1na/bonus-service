import pytest

from bonus_service.errors import OrderContractError
from bonus_service.order_client import OrderClient
from tests.helpers.order_service_stub import OrderServiceStub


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
