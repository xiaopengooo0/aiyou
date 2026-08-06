"""Agent Harness 的运行时契约。

这一层只描述单次 Agent Run 的边界和事件，不包含具体业务逻辑。
固定工作流可以创建/取消 Run，具体 Agent 只能在该边界内执行。
"""

from __future__ import annotations

import asyncio
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


class AgentRunError(RuntimeError):
    """可安全映射到客户端的 Agent 运行异常。"""

    code = "agent_run_error"
    public_message = "AI 处理暂时失败，请稍后重试。"


class AgentRunLimitExceeded(AgentRunError):
    code = "agent_step_limit_exceeded"
    public_message = "本次处理步骤过多，已安全停止。请缩小问题范围后重试。"


class AgentRunTimedOut(AgentRunError):
    code = "agent_run_timeout"
    public_message = "本次处理超时，已安全停止。请稍后重试。"


class AgentRunCancelled(AgentRunError):
    code = "agent_run_cancelled"
    public_message = "本次处理已取消。"


@dataclass(slots=True)
class ToolExecutionResult:
    """统一工具执行结果；模型仍消费 content，事件层消费结构化字段。"""

    ok: bool
    code: str
    content: str
    retryable: bool = False
    duration_ms: int = 0

    def event_payload(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "code": self.code,
            "content": self.content,
            "retryable": self.retryable,
            "duration_ms": self.duration_ms,
        }


@dataclass(slots=True)
class AgentRunContext:
    """一次 Agent 执行的预算、取消状态与事件序列。"""

    max_steps: int
    timeout_seconds: float
    run_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    started_monotonic: float = field(default_factory=time.monotonic)
    step_count: int = 0
    sequence: int = 0
    _cancelled: asyncio.Event = field(default_factory=asyncio.Event, repr=False)

    @property
    def remaining_seconds(self) -> float:
        elapsed = time.monotonic() - self.started_monotonic
        return max(0.0, self.timeout_seconds - elapsed)

    def cancel(self) -> None:
        self._cancelled.set()

    def ensure_active(self) -> None:
        if self._cancelled.is_set():
            raise AgentRunCancelled()
        if self.remaining_seconds <= 0:
            raise AgentRunTimedOut()

    def begin_step(self) -> int:
        self.ensure_active()
        if self.step_count >= self.max_steps:
            raise AgentRunLimitExceeded()
        self.step_count += 1
        return self.step_count

    def event(self, event_type: str, **payload: Any) -> dict[str, Any]:
        """生成向后兼容的顶层事件，同时补齐可回放元数据。"""
        self.sequence += 1
        return {
            "version": "1",
            "run_id": self.run_id,
            "seq": self.sequence,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "type": event_type,
            **payload,
        }
