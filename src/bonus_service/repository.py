import sqlite3
from collections.abc import Iterator
from contextlib import AbstractContextManager, closing, contextmanager
from decimal import Decimal
from pathlib import Path
from typing import Protocol, cast

from bonus_service.models import Operation, OperationKind


class BonusRepository(Protocol):
    def get_balance(self, user_id: str) -> Decimal: ...

    def get_operation(self, operation_id: str) -> Operation | None: ...

    def list_operations(self, user_id: str) -> list[Operation]: ...

    def save_operation(self, operation: Operation, balance: Decimal) -> None: ...


class RepositoryAccess(Protocol):
    def __call__(
        self, *, write: bool = False
    ) -> AbstractContextManager[BonusRepository]: ...


class SQLiteStorage:
    def __init__(self, path: Path) -> None:
        self.path = path
        with closing(sqlite3.connect(path)) as database:
            database.executescript(
                """
                CREATE TABLE IF NOT EXISTS balances (
                    user_id TEXT PRIMARY KEY,
                    balance TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS operations (
                    operation_id TEXT PRIMARY KEY,
                    order_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    amount TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS operations_user ON operations (user_id);
                """
            )

    @contextmanager
    def open(self, *, write: bool = False) -> Iterator[BonusRepository]:
        with closing(sqlite3.connect(self.path)) as database, database:
            database.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield SQLiteRepository(database)


class SQLiteRepository:
    def __init__(self, database: sqlite3.Connection) -> None:
        self.database = database

    def get_balance(self, user_id: str) -> Decimal:
        row = self.database.execute(
            "SELECT balance FROM balances WHERE user_id = ?", (user_id,)
        ).fetchone()
        return Decimal(row[0]) if row is not None else Decimal(0)

    def get_operation(self, operation_id: str) -> Operation | None:
        row = self.database.execute(
            """SELECT operation_id, order_id, user_id, kind, amount
               FROM operations WHERE operation_id = ?""",
            (operation_id,),
        ).fetchone()
        return read_operation(row) if row is not None else None

    def list_operations(self, user_id: str) -> list[Operation]:
        rows = self.database.execute(
            """SELECT operation_id, order_id, user_id, kind, amount
               FROM operations WHERE user_id = ? ORDER BY rowid""",
            (user_id,),
        )
        return [read_operation(row) for row in rows]

    def save_operation(self, operation: Operation, balance: Decimal) -> None:
        self.database.execute(
            """INSERT INTO operations (operation_id, order_id, user_id, kind, amount)
               VALUES (?, ?, ?, ?, ?)""",
            (
                operation.operation_id,
                operation.order_id,
                operation.user_id,
                operation.kind,
                str(operation.amount),
            ),
        )
        self.database.execute(
            """INSERT INTO balances (user_id, balance) VALUES (?, ?)
               ON CONFLICT (user_id) DO UPDATE SET balance = excluded.balance""",
            (operation.user_id, str(balance)),
        )


def read_operation(row: tuple[str, str, str, str, str]) -> Operation:
    operation_id, order_id, user_id, kind, amount = row
    return Operation(operation_id, order_id, user_id, cast(OperationKind, kind), Decimal(amount))
