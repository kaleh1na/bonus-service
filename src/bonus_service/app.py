from collections.abc import Iterator
from contextlib import contextmanager
from os import getenv
from pathlib import Path
from threading import Lock

from fastapi import FastAPI

from bonus_service.api import register_routes
from bonus_service.order_client import OrderClient, OrderGateway
from bonus_service.repository import BonusRepository, RepositoryAccess, SQLiteStorage
from bonus_service.service import BonusService


def create_app(
    *,
    repository: BonusRepository | None = None,
    order_client: OrderGateway | None = None,
    storage_path: Path | None = None,
    order_service_url: str | None = None,
) -> FastAPI:
    if repository is None:
        path = storage_path or Path(getenv("BONUS_STORAGE_PATH", "bonuses.sqlite3"))
        open_repository = SQLiteStorage(path).open
    else:
        open_repository = locked_repository_access(repository)

    if order_client is None:
        url = order_service_url or getenv("ORDER_SERVICE_URL", "http://127.0.0.1:8001")
        order_client = OrderClient(url)

    app = FastAPI(title="Bonus Service")
    register_routes(app, BonusService(open_repository, order_client))
    return app


def locked_repository_access(repository: BonusRepository) -> RepositoryAccess:
    lock = Lock()

    @contextmanager
    def open_repository(*, write: bool = False) -> Iterator[BonusRepository]:
        with lock:
            yield repository

    return open_repository
