from pathlib import Path

from fastapi import FastAPI

from bonus_service.order_client import OrderGateway
from bonus_service.repository import BonusRepository


def create_app(
    *,
    repository: BonusRepository | None = None,
    order_client: OrderGateway | None = None,
    storage_path: Path | None = None,
    order_service_url: str | None = None,
) -> FastAPI:
    return FastAPI()
