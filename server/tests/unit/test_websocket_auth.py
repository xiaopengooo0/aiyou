from __future__ import annotations

from types import SimpleNamespace

import pytest

import api.ws.chat_handler as chat_handler


class FakeWebSocket:
    def __init__(self, protocols: str = "") -> None:
        self.headers = {"sec-websocket-protocol": protocols}
        self.closed: tuple[int, str] | None = None

    async def close(self, code: int, reason: str) -> None:
        self.closed = (code, reason)


def test_websocket_token_is_read_from_subprotocol_not_url() -> None:
    ws = FakeWebSocket("aiyou.v1, aiyou.jwt.header.payload.signature")

    assert chat_handler._extract_websocket_token(ws) == "header.payload.signature"


@pytest.mark.asyncio
async def test_websocket_without_token_is_rejected_before_database_access(monkeypatch) -> None:
    ws = FakeWebSocket("aiyou.v1")

    def forbidden_session_factory():
        raise AssertionError("unauthenticated connection must not query the database")

    monkeypatch.setattr(chat_handler, "AsyncSessionLocal", forbidden_session_factory)

    result = await chat_handler._authenticate_websocket_session(
        ws,
        "00000000-0000-0000-0000-000000000001",
    )

    assert result is None
    assert ws.closed == (4401, "unauthorized")
