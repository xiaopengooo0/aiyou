"""爱游 — 对话上下文管理。"""

from __future__ import annotations

import json
from typing import Any

from app.config import settings

# 上下文窗口最大消息数（防止 token 溢出）
MAX_CONTEXT_MESSAGES = 50


class ContextManager:
    """管理 Agent 对话的上下文窗口。

    负责：
    - 截断过长的消息历史
    - 注入行程上下文（如有）
    - 格式化系统变量
    """

    @staticmethod
    def trim_history(
        messages: list[dict[str, Any]],
        max_messages: int = MAX_CONTEXT_MESSAGES,
    ) -> list[dict[str, Any]]:
        """保留最近的消息，防止上下文溢出。"""
        if len(messages) <= max_messages:
            return messages
        # 保留第一条 system 消息（如有）+ 最近的 N-1 条
        first = messages[:1] if messages and messages[0]["role"] == "system" else []
        return first + messages[-(max_messages - len(first)):]

    @staticmethod
    def inject_trip_context(
        messages: list[dict[str, Any]],
        trip_summary: str | None = None,
    ) -> list[dict[str, Any]]:
        """在上下文中注入当前行程信息。"""
        if not trip_summary:
            return messages

        context_msg = {
            "role": "user",
            "content": f"[当前行程上下文]\n{trip_summary}",
            "_context": True,  # 内部标记，不发送给 API
        }
        # 插入到第一条 user 消息之前
        for i, msg in enumerate(messages):
            if msg["role"] == "user":
                messages.insert(i, context_msg)
                break
        else:
            messages.append(context_msg)
        return messages

    @staticmethod
    def format_trip_summary(trip_data: dict[str, Any]) -> str:
        """将行程数据格式化为可读的摘要文本。"""
        lines = [
            f"行程：{trip_data.get('title', '未命名')}",
            f"出发地：{trip_data.get('origin_name', '未知')}",
            f"目的地：{trip_data.get('destination_name', '未知')}",
        ]
        if trip_data.get("start_date"):
            lines.append(f"日期：{trip_data['start_date']} ~ {trip_data.get('end_date', '?')}")
        if trip_data.get("total_distance_km"):
            lines.append(f"总里程：{trip_data['total_distance_km']}km")
        if trip_data.get("days"):
            lines.append(f"天数：{len(trip_data['days'])}天")
        return "\n".join(lines)
