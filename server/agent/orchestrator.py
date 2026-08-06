"""爱游 — Agent 编排器。

根据用户输入意图，将请求路由到合适的 Agent。
"""

from __future__ import annotations

import re
from collections.abc import Awaitable, Callable
from typing import Any

from agent.base import BaseAgent, ToolDef
from agent.planner import PlannerAgent
from agent.qa import QAAgent
from agent.roadbook import RoadbookAgent
from agent.runtime import AgentRunContext
from models.enums import AgentType
from tools.registry import PLANNER_TOOLS, QA_TOOLS, ROADBOOK_TOOLS

# ── 意图匹配规则 ──
_PLANNER_PATTERNS = [
    r"规划", r"安排", r"行程", r"路线", r"自驾", r"从.{1,10}到.{1,10}",
    r"去.*旅游", r"去.*玩", r"帮我.*安排", r"天.*天行程",
]
_ROADBOOK_PATTERNS = [
    r"路书", r"写.*路书", r"生成路书", r"游记", r"旅行日记",
]


def classify_intent(user_message: str) -> AgentType:
    """基于规则匹配的用户意图分类。"""
    if any(re.search(p, user_message) for p in _PLANNER_PATTERNS):
        return AgentType.PLANNER
    if any(re.search(p, user_message) for p in _ROADBOOK_PATTERNS):
        return AgentType.ROADBOOK
    return AgentType.QA


def _tools_for_type(agent_type: AgentType) -> list[ToolDef]:
    """根据 Agent 类型返回对应的工具集。"""
    if agent_type == AgentType.PLANNER:
        return PLANNER_TOOLS
    if agent_type == AgentType.ROADBOOK:
        return ROADBOOK_TOOLS
    return QA_TOOLS


class Orchestrator:
    """多 Agent 编排器。

    根据意图将对话路由到对应的 Agent 实例。
    每个 Agent 自动获得对应类型的工具集。
    """

    def __init__(self) -> None:
        self._agents: dict[AgentType, BaseAgent] = {}

    def _get_agent(self, agent_type: AgentType) -> BaseAgent:
        if agent_type not in self._agents:
            tools = _tools_for_type(agent_type)
            if agent_type == AgentType.PLANNER:
                self._agents[agent_type] = PlannerAgent(tool_defs=tools)
            elif agent_type == AgentType.ROADBOOK:
                self._agents[agent_type] = RoadbookAgent(tool_defs=tools)
            else:
                self._agents[agent_type] = QAAgent(tool_defs=tools)
        return self._agents[agent_type]

    def tool_versions(self, agent_type: AgentType) -> dict[str, str]:
        return {tool.name: tool.version for tool in _tools_for_type(agent_type)}

    def chat(
        self,
        message: str,
        history: list[dict[str, Any]] | None = None,
        agent_type: AgentType | None = None,
    ) -> tuple[list[dict[str, Any]], AgentType]:
        """执行一次对话。

        Args:
            message: 用户消息
            history: 历史对话列表
            agent_type: 强制指定 Agent 类型，None 则自动分类

        Returns:
            (完整消息列表, 使用的 Agent 类型)
        """
        if agent_type is None:
            agent_type = classify_intent(message)

        agent = self._get_agent(agent_type)
        messages = list(history) if history else []
        messages.append({"role": "user", "content": message})

        result = agent.run(messages)
        return result, agent_type

    async def chat_stream(
        self,
        message: str,
        history: list[dict[str, Any]] | None = None,
        agent_type: AgentType | None = None,
        emit: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
        run_context: AgentRunContext | None = None,
    ) -> tuple[list[dict[str, Any]], AgentType]:
        """流式执行一次对话。"""
        if agent_type is None:
            agent_type = classify_intent(message)

        agent = self._get_agent(agent_type)
        messages = list(history) if history else []
        messages.append({"role": "user", "content": message})

        result = await agent.run_stream(
            messages,
            emit=emit,
            run_context=run_context,
        )
        return result, agent_type
