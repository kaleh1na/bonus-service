import json
from decimal import Decimal
from http.client import HTTPException
from typing import Protocol
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

from bonus_service.errors import BonusError, OrderContractError
from bonus_service.models import Order

ORDER_STATUSES = frozenset({"CREATED", "PAID", "RETURNED"})


class OrderGateway(Protocol):
    def get_order(self, order_id: str) -> Order: ...


class OrderClient:
    def __init__(self, base_url: str, timeout: float = 2.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def get_order(self, order_id: str) -> Order:
        payload = self._fetch(order_id)
        return _parse_order(payload, order_id)

    def _fetch(self, order_id: str) -> object:
        url = f"{self.base_url}/orders/{quote(order_id, safe='')}"
        request = Request(url, headers={"Accept": "application/json"})
        try:
            with urlopen(request, timeout=self.timeout) as response:
                body = response.read()
        except HTTPError as error:
            error.close()
            if error.code == 404:
                raise BonusError("ORDER_NOT_FOUND") from error
            raise BonusError("ORDER_UNAVAILABLE") from error
        except (OSError, HTTPException) as error:
            raise BonusError("ORDER_UNAVAILABLE") from error

        try:
            return json.loads(body, parse_int=Decimal, parse_float=Decimal)
        except ValueError as error:
            raise OrderContractError("body") from error


def _parse_order(payload: object, order_id: str) -> Order:
    if not isinstance(payload, dict):
        raise OrderContractError("body")

    response_order_id = _require_string(payload, "orderId")
    if response_order_id != order_id:
        raise OrderContractError("orderId")
    user_id = _require_string(payload, "userId")
    total_amount = _require_amount(payload, "totalAmount")
    bonus_paid = _require_amount(payload, "bonusPaid")
    if bonus_paid > total_amount:
        raise OrderContractError("bonusPaid")
    status = _require_string(payload, "status")
    if status not in ORDER_STATUSES:
        raise OrderContractError("status")

    return Order(response_order_id, user_id, total_amount, bonus_paid, status)


def _require_string(payload: dict[str, object], field: str) -> str:
    value = payload.get(field)
    if not isinstance(value, str):
        raise OrderContractError(field)
    return value


def _require_amount(payload: dict[str, object], field: str) -> Decimal:
    value = payload.get(field)
    if not isinstance(value, Decimal) or value < 0:
        raise OrderContractError(field)
    return value
