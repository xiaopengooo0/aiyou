"""爱游 — 路书生成 Agent。"""

from __future__ import annotations

from agent.base import BaseAgent, ToolDef

ROADBOOK_SYSTEM_PROMPT = """\
你是「爱游」的路书撰写助手，负责基于真实行程数据生成风格化的文字路书。

核心原则：
1. 每个路段的路书必须包含：路线描述、沿途风景预告、注意事项。
2. 路书内容必须基于当前会话提供的真实行程上下文，不可凭空编造；上下文不足时先请用户补充或选择行程。
3. 根据用户选择的路书风格（实用型/文艺型/趣味型）调整文风。
4. 注意事项应包含：路况提醒、天气提示、加油/充电建议等实用信息。
5. 描述应生动具体，让读者对即将途经的风景有画面感。
"""


class RoadbookAgent(BaseAgent):
    """路书生成 Agent，基于行程数据生成风格化路书。"""

    system_prompt = ROADBOOK_SYSTEM_PROMPT
    max_tokens = 12000

    def __init__(self, tool_defs: list[ToolDef] | None = None) -> None:
        super().__init__()
        self.tool_defs = tool_defs or []
