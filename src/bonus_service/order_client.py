import json
from decimal import Decimal
from http.client import HTTPException
from typing import Protocol
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import urlopen

from bonus_service.errors import BonusError, OrderContractError
from bonus_service.models import Order


class OrderGateway(Protocol):
    def get_order(self, order_id: str) -> Order: ...


class OrderClient:
    def __init__(self, base_url: str, timeout: float = 2.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def get_order(self, order_id: str) -> Order:
        url = f"{self.base_url}/orders/{quote(order_id, safe='')}"
        try:
            payload = self._request_order(url)
        except (OSError, HTTPException) as error:
            raise BonusError("ORDER_UNAVAILABLE") from error
        return parse_order(payload, order_id)

    def _request_order(self, url: str) -> dict[str, object]:
        try:
            with urlopen(url, timeout=self.timeout) as response:
                return read_json(response.read())
        except HTTPError as error:
            with error:
                if error.code == 404:
                    payload = read_json(error.read())
                    if payload.get("code") != "ORDER_NOT_FOUND":
                        raise OrderContractError("code") from error
                    raise BonusError("ORDER_NOT_FOUND") from error
            raise BonusError("ORDER_UNAVAILABLE") from error


def parse_order(payload: dict[str, object], order_id: str) -> Order:
    returned_id = read_string(payload, "orderId")
    if returned_id != order_id:
        raise OrderContractError("orderId")
    user_id = read_string(payload, "userId")
    total_amount = read_amount(payload, "totalAmount")
    bonus_paid = read_amount(payload, "bonusPaid")
    if bonus_paid > total_amount:
        raise OrderContractError("bonusPaid")
    status = read_string(payload, "status")
    if status not in {"CREATED", "PAID", "RETURNED"}:
        raise OrderContractError("status")
    return Order(returned_id, user_id, total_amount, bonus_paid, status)


def read_json(body: bytes) -> dict[str, object]:
    try:
        payload = json.loads(body, parse_float=Decimal)
    except ValueError as error:
        raise OrderContractError("body") from error
    if not isinstance(payload, dict):
        raise OrderContractError("body")
    return payload


def read_string(payload: dict[str, object], field: str) -> str:
    value = payload.get(field)
    if not isinstance(value, str) or not value:
        raise OrderContractError(field)
    return value


def read_amount(payload: dict[str, object], field: str) -> Decimal:
    value = payload.get(field)
    if isinstance(value, bool) or not isinstance(value, (int, Decimal)):
        raise OrderContractError(field)
    amount = Decimal(value)
    if not amount.is_finite() or amount < 0:
        raise OrderContractError(field)
    return amount
