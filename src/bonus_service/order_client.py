from typing import Protocol

from bonus_service.models import Order


class OrderGateway(Protocol):
    def get_order(self, order_id: str) -> Order: ...


class OrderClient:
    def __init__(self, base_url: str, timeout: float = 2.0) -> None:
        self.base_url = base_url
        self.timeout = timeout

    def get_order(self, order_id: str) -> Order:
        raise NotImplementedError
