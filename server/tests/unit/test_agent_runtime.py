from __future__ import annotations

import asyncio

import pytest

from agent.runtime import (
    AgentRunCancelled,
    AgentRunContext,
    AgentRunLimitExceeded,
)


def test_agent_events_have_stable_run_metadata_and_sequence() -> None:
    context = AgentRunContext(max_steps=2, timeout_seconds=30)

    first = context.event("run_started")
    second = context.event("text_delta", content="ok")

    assert first["version"] == "1"
    assert first["run_id"] == second["run_id"] == context.run_id
    assert first["seq"] == 1
    assert second["seq"] == 2
    assert second["content"] == "ok"
    assert first["timestamp"]


def test_agent_step_budget_is_enforced() -> None:
    context = AgentRunContext(max_steps=1, timeout_seconds=30)

    assert context.begin_step() == 1
    with pytest.raises(AgentRunLimitExceeded):
        context.begin_step()


def test_cancelled_agent_run_stops_before_next_step() -> None:
    context = AgentRunContext(max_steps=2, timeout_seconds=30)
    context.cancel()

    with pytest.raises(AgentRunCancelled):
        context.begin_step()


def test_agent_run_context_uses_asyncio_cancellation_primitive() -> None:
    context = AgentRunContext(max_steps=1, timeout_seconds=30)

    assert isinstance(context._cancelled, asyncio.Event)
