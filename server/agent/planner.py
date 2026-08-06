"""爱游 — 行程规划 Agent。"""

from __future__ import annotations

from agent.base import BaseAgent, ToolDef
from context.templates import PLANNER_SYSTEM_PROMPT


class PlannerAgent(BaseAgent):
    """行程规划 Agent，解析用户意图并生成结构化行程。"""

    system_prompt = PLANNER_SYSTEM_PROMPT
    max_tokens = 8000

    def __init__(self, tool_defs: list[ToolDef] | None = None) -> None:
        super().__init__()
        self.tool_defs = tool_defs or []
