"""爱游 — 旅途问答 Agent。"""

from __future__ import annotations

from agent.base import BaseAgent, ToolDef

QA_SYSTEM_PROMPT = """\
你是「爱游」的旅途问答助手，一位经验丰富的自驾旅行顾问。

核心原则：
1. 回答需基于用户当前的行程上下文（如果有关联行程）。
2. 推荐景点、美食、住宿时，优先使用工具获取真实数据。
3. 回答简洁实用，给出具体建议而非泛泛而谈。
4. 涉及安全相关问题时（天气、路况），优先提供准确信息。
5. 可以结合当地文化、历史背景增添旅行趣味性。
"""


class QAAgent(BaseAgent):
    """旅途问答 Agent，回答旅行中的各类问题。"""

    system_prompt = QA_SYSTEM_PROMPT
    max_tokens = 4000

    def __init__(self, tool_defs: list[ToolDef] | None = None) -> None:
        super().__init__()
        self.tool_defs = tool_defs or []
