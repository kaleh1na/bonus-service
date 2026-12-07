from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from bonus_service.app import create_app
from bonus_service.order_client import OrderClient
from tests.helpers.fakes import FakeOrderClient, InMemoryRepository
from tests.helpers.http_server import run_app
from tests.helpers.order_service_stub import OrderServiceStub
from tests.helpers.orders import order_data


@pytest.fixture
def memory_repository() -> InMemoryRepository:
    return InMemoryRepository()


@pytest.fixture
def fake_order_client() -> FakeOrderClient:
    return FakeOrderClient()


@pytest.fixture
def api_client(
    memory_repository: InMemoryRepository, fake_order_client: FakeOrderClient
) -> Iterator[TestClient]:
    app = create_app(repository=memory_repository, order_client=fake_order_client)
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client


@pytest.fixture
def order_service() -> Iterator[OrderServiceStub]:
    with OrderServiceStub() as server:
        yield server


@pytest.fixture
def order_client(order_service: OrderServiceStub) -> OrderClient:
    return OrderClient(order_service.base_url)


@pytest.fixture
def order_payload() -> dict[str, object]:
    return order_data(bonus_paid=600)


@pytest.fixture
def storage_path(tmp_path: Path) -> Path:
    return tmp_path / "bonuses"


@pytest.fixture
def system_client(
    storage_path: Path, order_service: OrderServiceStub
) -> Iterator[httpx.Client]:
    app = create_app(
        storage_path=storage_path, order_service_url=order_service.base_url
    )
    with run_app(app) as base_url:
        with httpx.Client(base_url=base_url, timeout=5, trust_env=False) as client:
            yield client
