from __future__ import annotations

import asyncio

import pytest

from agent.base import BaseAgent, ToolDef
from app.config import settings


def _agent_with(tool: ToolDef) -> BaseAgent:
    agent = BaseAgent.__new__(BaseAgent)
    agent.tool_defs = [tool]
    return agent


@pytest.mark.asyncio
async def test_async_tool_handler_stays_on_server_event_loop() -> None:
    server_loop = asyncio.get_running_loop()

    async def async_handler(value: str) -> str:
        assert asyncio.get_running_loop() is server_loop
        return f"async:{value}"

    def forbidden_sync_handler(value: str) -> str:
        raise AssertionError("async execution must not use the sync bridge")

    agent = _agent_with(ToolDef(
        name="database_tool",
        description="test",
        input_schema={"type": "object"},
        handler=forbidden_sync_handler,
        async_handler=async_handler,
    ))

    result = await agent._execute_tool("database_tool", {"value": "ok"})

    assert result == "async:ok"


@pytest.mark.asyncio
async def test_async_tool_timeout_cancels_coroutine(monkeypatch) -> None:
    cancelled = asyncio.Event()

    async def hanging_handler() -> str:
        try:
            await asyncio.Event().wait()
        finally:
            cancelled.set()

    monkeypatch.setattr(settings, "AGENT_TOOL_TIMEOUT_SECONDS", 0.01)
    agent = _agent_with(ToolDef(
        name="hanging_tool",
        description="test",
        input_schema={"type": "object"},
        async_handler=hanging_handler,
    ))

    result = await agent._execute_tool("hanging_tool", {})

    assert "执行超时" in result
    assert cancelled.is_set()
