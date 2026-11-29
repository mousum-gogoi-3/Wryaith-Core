"""Minimal import and health-endpoint verification tests."""

import anyio
from starlette.requests import Request

from wryaith.api.app import app


def test_app_import_and_health_route() -> None:
    """Verify FastAPI app imports cleanly and /health responds without a DB."""
    health_routes = [route for route in app.routes if getattr(route, "path", None) == "/health"]
    assert len(health_routes) == 1

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "GET",
        "path": "/health",
        "raw_path": b"/health",
        "query_string": b"",
        "headers": [],
        "client": ("127.0.0.1", 0),
        "server": ("127.0.0.1", 8000),
        "scheme": "http",
    }

    async def _receive() -> dict[str, object]:
        return {"type": "http.request", "body": b"", "more_body": False}

    messages: list[dict[str, object]] = []

    async def _send(message: dict[str, object]) -> None:
        messages.append(message)

    async def _run() -> None:
        await app(scope, _receive, _send)

    anyio.run(_run)

    assert messages[0]["type"] == "http.response.start"
    assert messages[0]["status"] == 200
    assert b'"status":"ok"' in messages[1]["body"]

