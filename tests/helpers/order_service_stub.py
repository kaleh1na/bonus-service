import json
from contextlib import suppress
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from time import sleep
from types import TracebackType
from typing import Self


class OrderServiceStub:
    def __init__(self) -> None:
        self.responses: dict[str, tuple[int, dict[str, object], float]] = {}
        self.requests: list[tuple[str, str]] = []
        stub = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                stub.requests.append(("GET", self.path))
                status_code, payload, delay = stub.responses.get(
                    self.path, (404, {"code": "ORDER_NOT_FOUND"}, 0)
                )
                body = json.dumps(payload).encode()
                self.send_response(status_code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                if delay:
                    sleep(delay)
                with suppress(BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    self.wfile.write(body)

            def log_message(self, message: str, *args: object) -> None:
                return

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = Thread(
            target=self.server.serve_forever,
            kwargs={"poll_interval": 0.01},
            daemon=True,
        )

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.server.server_port}"

    def set_order(
        self,
        order_id: str,
        payload: dict[str, object],
        status_code: int = 200,
        *,
        delay: float = 0,
    ) -> None:
        self.responses[f"/orders/{order_id}"] = (status_code, deepcopy(payload), delay)

    def __enter__(self) -> Self:
        self.thread.start()
        return self

    def __exit__(
        self,
        exception_type: type[BaseException] | None,
        exception: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        if self.thread.is_alive():
            raise TimeoutError("Order Service stub did not stop")
