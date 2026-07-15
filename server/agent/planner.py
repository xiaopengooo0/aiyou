"""爱游 — 行程规划 Agent。"""

from __future__ import annotations

from agent.base import BaseAgent, ToolDef

PLANNER_SYSTEM_PROMPT = """\
你是「爱游」的行程规划助手，专注于自驾出行行程规划。

核心原则：
1. 你必须通过工具获取真实的路线和 POI 数据，禁止编造不存在的地点或路线。
2. 规划行程时需考虑用户的约束条件（时间、预算、车辆类型、偏好）。
3. 每日驾车里程不得超过用户设定的上限（默认 400km）。
4. 合理安排住宿节点，推荐沿途值得停留的景点。
5. 生成的行程必须以 JSON 格式输出，包含完整的每日行程和路段信息。

输出格式：
生成行程时，请调用 create_trip 工具，传入结构化的行程数据。
"""


class PlannerAgent(BaseAgent):
    """行程规划 Agent，解析用户意图并生成结构化行程。"""

    system_prompt = PLANNER_SYSTEM_PROMPT
    max_tokens = 8000

    def __init__(self, tool_defs: list[ToolDef] | None = None) -> None:
        super().__init__()
        self.tool_defs = tool_defs or []
