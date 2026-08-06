"""Agent Harness 运行记录持久化。"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select, update

from agent.runtime import AgentRunContext
from app.config import settings
from db.session import AsyncSessionLocal
from models.db import AgentRun, AgentStep, AgentToolCall

logger = logging.getLogger(__name__)
_SENSITIVE_KEYS = {"token", "access_token", "api_key", "secret", "password", "cookie", "authorization"}


def _redact_input(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: "[REDACTED]" if key.lower() in _SENSITIVE_KEYS else _redact_input(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_redact_input(item) for item in value]
    return value


class AgentRunRecorder:
    """将稀疏 Harness 事件落库；文本 delta 仍由聊天消息负责持久化。"""

    def __init__(
        self,
        context: AgentRunContext,
        user_id: uuid.UUID,
        session_id: uuid.UUID,
        agent_type: str,
        tool_versions: dict[str, str],
    ) -> None:
        self.context = context
        self.run_id = uuid.UUID(context.run_id)
        self.user_id = user_id
        self.session_id = session_id
        self.agent_type = agent_type
        self.tool_versions = tool_versions

    async def start(self) -> None:
        async with AsyncSessionLocal() as db:
            db.add(AgentRun(
                id=self.run_id,
                user_id=self.user_id,
                session_id=self.session_id,
                agent_type=self.agent_type,
                status="running",
                model_id=settings.MODEL_ID,
                max_steps=self.context.max_steps,
                timeout_seconds=self.context.timeout_seconds,
                tool_versions=self.tool_versions,
            ))
            await db.commit()

    async def record_event(self, event: dict[str, Any]) -> None:
        event_type = event.get("type")
        if event_type not in {"step_started", "step_completed", "tool_call", "tool_result"}:
            return
        step_index = int(event.get("step") or 0)
        async with AsyncSessionLocal() as db:
            step_id: uuid.UUID | None = None
            if step_index > 0:
                result = await db.execute(
                    select(AgentStep).where(
                        AgentStep.run_id == self.run_id,
                        AgentStep.step_index == step_index,
                    )
                )
                step = result.scalar_one_or_none()
                if step is None:
                    step = AgentStep(run_id=self.run_id, step_index=step_index)
                    db.add(step)
                    await db.flush()
                step_id = step.id

            if event_type == "step_completed" and step_id is not None:
                await db.execute(
                    update(AgentStep)
                    .where(AgentStep.id == step_id)
                    .values(
                        status=str(event.get("status") or "completed"),
                        completed_at=datetime.now(timezone.utc),
                    )
                )
                await db.commit()
                return
            if event_type == "step_started":
                await db.commit()
                return

            call_id = str(event.get("call_id") or "")
            if event_type == "tool_call":
                tool_name = str(event.get("name") or "unknown")
                db.add(AgentToolCall(
                    run_id=self.run_id,
                    step_id=step_id,
                    call_id=call_id,
                    tool_name=tool_name,
                    tool_version=str(event.get("tool_version") or self.tool_versions.get(tool_name, "1")),
                    risk_level=str(event.get("risk_level") or "READ_ONLY"),
                    input_data=_redact_input(event.get("input")),
                ))
            else:
                await db.execute(
                    update(AgentToolCall)
                    .where(
                        AgentToolCall.run_id == self.run_id,
                        AgentToolCall.call_id == call_id,
                    )
                    .values(
                        status="completed" if event.get("ok") else "failed",
                        output_text=str(event.get("content") or "")[:50000],
                        result_code=str(event.get("code") or "unknown"),
                        retryable=bool(event.get("retryable")),
                        duration_ms=event.get("duration_ms"),
                        completed_at=datetime.now(timezone.utc),
                    )
                )
            await db.commit()

    async def finish(self, status: str, error_code: str | None = None) -> None:
        now = datetime.now(timezone.utc)
        async with AsyncSessionLocal() as db:
            await db.execute(
                update(AgentRun)
                .where(AgentRun.id == self.run_id)
                .values(
                    status=status,
                    step_count=self.context.step_count,
                    error_code=error_code,
                    completed_at=now,
                )
            )
            await db.execute(
                update(AgentStep)
                .where(
                    AgentStep.run_id == self.run_id,
                    AgentStep.status == "running",
                )
                .values(status=status, completed_at=now)
            )
            await db.commit()

    async def safe_record_event(self, event: dict[str, Any]) -> None:
        try:
            await self.record_event(event)
        except Exception:
            logger.exception(
                "Failed to persist Agent event | run_id=%s type=%s",
                self.run_id,
                event.get("type"),
            )
