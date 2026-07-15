"""爱游 — WebSocket AI 对话处理器。

事件协议（Server → Client）:
    text_delta    — AI 文本片段
    tool_call     — 工具调用开始（名称 + 参数）
    tool_result   — 工具调用结果
    trip_card     — 行程卡片数据（前端渲染为富组件）
    done          — 回合结束
    error         — 错误信息
"""

from __future__ import annotations

import json
import logging
import uuid
from typing import Any

from fastapi import WebSocket, WebSocketDisconnect
from sqlalchemy import select

from db.session import AsyncSessionLocal
from models.db import ChatMessage, ChatSession
from models.enums import AgentType, ChatRole
from agent.orchestrator import Orchestrator

logger = logging.getLogger(__name__)


def _trip_input_to_plan(trip_input: dict) -> dict:
    """将 create_trip 工具的输入格式转换为 trip_service.create_trip_from_plan 所需的 plan_data 格式。

    工具输入: {trip_name, origin, destination, total_days, itinerary: [{day, title, description, ...}]}
    plan_data: {title, origin_name, destination_name, days: [{day_index, summary, segments: [...]}]}
    """
    days = []
    for item in trip_input.get("itinerary", []):
        segments = []
        for seg in item.get("drive_segments", []):
            segments.append({
                "segment_index": len(segments) + 1,
                "origin_name": seg.get("origin", ""),
                "destination_name": seg.get("destination", ""),
                "distance_km": seg.get("distance"),
                "duration_minutes": seg.get("duration"),
                "notes": None,
            })
        days.append({
            "day_index": item.get("day", 1),
            "summary": item.get("description", item.get("title", "")),
            "total_distance_km": None,
            "total_duration_hours": None,
            "stay_city": (item.get("accommodation") or {}).get("location"),
            "segments": segments,
        })

    return {
        "title": trip_input.get("trip_name", "未命名行程"),
        "origin_name": trip_input.get("origin", ""),
        "destination_name": trip_input.get("destination", ""),
        "days": days,
    }


class ConnectionManager:
    """WebSocket 连接管理器。"""

    def __init__(self) -> None:
        self.active_connections: dict[str, WebSocket] = {}

    async def connect(self, session_id: str, ws: WebSocket) -> None:
        await ws.accept()
        self.active_connections[session_id] = ws

    def disconnect(self, session_id: str) -> None:
        self.active_connections.pop(session_id, None)

    async def send_json(self, session_id: str, data: dict) -> None:
        ws = self.active_connections.get(session_id)
        if ws:
            try:
                await ws.send_json(data)
            except Exception:
                logger.warning("Failed to send to session %s", session_id)


manager = ConnectionManager()

# 全局单例 Orchestrator（内部 Agent 无状态，可安全复用）
_orchestrator: Orchestrator | None = None


def _get_orchestrator() -> Orchestrator:
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = Orchestrator()
    return _orchestrator


def _extract_tool_calls(
    content_blocks: list[dict],
) -> list[dict[str, Any]]:
    """从 assistant 消息的 content blocks 中提取 tool_use blocks。"""
    calls = []
    for block in content_blocks:
        if isinstance(block, dict) and block.get("type") == "tool_use":
            calls.append({
                "id": block.get("id", ""),
                "name": block.get("name", ""),
                "input": block.get("input", {}),
            })
    return calls


def _extract_text(content: list[dict] | str) -> str:
    """从消息 content 中提取纯文本。"""
    if isinstance(content, str):
        return content
    parts = []
    for block in content:
        if isinstance(block, dict) and block.get("type") == "text":
            parts.append(block.get("text", ""))
    return "".join(parts)


async def chat_websocket_handler(ws: WebSocket, session_id: str) -> None:
    """处理 WebSocket AI 对话。"""
    await manager.connect(session_id, ws)
    logger.info("WS connected: session=%s", session_id)

    try:
        while True:
            raw = await ws.receive_text()
            data = json.loads(raw)
            user_content = data.get("content", "").strip()

            if not user_content:
                continue

            logger.info("收到消息 session=%s: %s", session_id, user_content[:80])

            # ── 保存用户消息 & 加载历史 ──
            sid = uuid.UUID(session_id)
            async with AsyncSessionLocal() as db:
                result = await db.execute(
                    select(ChatSession).where(ChatSession.id == sid)
                )
                session = result.scalar_one_or_none()
                if session is None:
                    await manager.send_json(session_id, {
                        "type": "error", "content": "会话不存在",
                    })
                    continue

                user_msg = ChatMessage(
                    session_id=sid, role=ChatRole.USER, content=user_content,
                )
                db.add(user_msg)
                await db.commit()

                # 加载完整历史
                result = await db.execute(
                    select(ChatMessage)
                    .where(ChatMessage.session_id == sid)
                    .order_by(ChatMessage.created_at.asc())
                )
                history = [
                    {"role": msg.role.value, "content": msg.content}
                    for msg in result.scalars().all()
                ]
                agent_type = AgentType(session.agent_type)

            # ── 调用 Agent（真实流式输出）──
            try:
                orchestrator = _get_orchestrator()
                messages_result = await orchestrator.chat_stream(
                    message=user_content,
                    history=history[:-1] if len(history) > 1 else [],
                    agent_type=agent_type,
                    emit=lambda event: manager.send_json(session_id, event),
                )

                # orchestrator.chat() 返回 (messages_list, agent_type)
                if isinstance(messages_result, tuple):
                    messages, _used_type = messages_result
                else:
                    messages = messages_result

                logger.info("Agent 返回 %d 条消息", len(messages))

                # messages 是完整消息列表；text/tool 事件已经在 run_stream 中实时发送
                all_tool_data: list[dict] = []  # 收集所有 tool_call 数据

                for msg in messages:
                    # 健壮性检查：确保 msg 是字典
                    if not isinstance(msg, dict):
                        logger.warning(f"Skipping non-dict message: {type(msg)}")
                        continue

                    content = msg.get("content")
                    role = msg.get("role")

                    # ── assistant 消息：收集 tool_call 数据 ──
                    if role == "assistant" and isinstance(content, list):
                        tool_calls = _extract_tool_calls(content)
                        for tc in tool_calls:
                            all_tool_data.append(tc)

                # 从最终消息中提取完整文本用于持久化
                full_text_parts: list[str] = []
                for msg in messages:
                    content = msg.get("content") if isinstance(msg, dict) else None
                    role = msg.get("role") if isinstance(msg, dict) else None
                    if role == "assistant" and isinstance(content, list):
                        text_part = _extract_text(content)
                        if text_part:
                            full_text_parts.append(text_part)

                assistant_text = "".join(full_text_parts).strip()
                if not assistant_text and all_tool_data:
                    assistant_text = "已为您完成行程规划，详情见下方卡片。"

                # ── 推送行程卡片 + 持久化到 DB（如有 create_trip 工具调用）──
                for tc in all_tool_data:
                    if tc["name"] == "create_trip":
                        trip_input = tc["input"]

                        # 推送卡片到前端
                        await manager.send_json(session_id, {
                            "type": "trip_card",
                            "trip_data": trip_input,
                        })

                        # 持久化行程到 trips/trip_days/trip_segments 表
                        try:
                            from services.trip_service import create_trip_from_plan

                            plan_data = _trip_input_to_plan(trip_input)
                            async with AsyncSessionLocal() as db:
                                trip = await create_trip_from_plan(
                                    user_id=session.user_id,
                                    plan_data=plan_data,
                                    db=db,
                                )
                                logger.info("行程已持久化: id=%s title=%s",
                                            trip.id, trip.title)

                                # 将 trip_id 关联到会话
                                session_obj = (await db.execute(
                                    select(ChatSession).where(ChatSession.id == sid)
                                )).scalar_one_or_none()
                                if session_obj is not None:
                                    session_obj.trip_id = trip.id
                                await db.commit()

                                # 通知前端 trip_id（可用于跳转详情页）
                                await manager.send_json(session_id, {
                                    "type": "trip_card",
                                    "trip_data": {**trip_input, "_trip_id": str(trip.id)},
                                })
                        except Exception as persist_err:
                            logger.exception("行程持久化失败: %s", persist_err)

                await manager.send_json(session_id, {"type": "done"})

                # ── 持久化助手消息 ──
                async with AsyncSessionLocal() as db:
                    # 存储完整的内容（文本 + 工具数据 JSON）
                    save_content = assistant_text
                    if all_tool_data:
                        save_content = json.dumps({
                            "text": assistant_text,
                            "tools": all_tool_data,
                        }, ensure_ascii=False)

                    db.add(ChatMessage(
                        session_id=sid,
                        role=ChatRole.ASSISTANT,
                        content=save_content,
                    ))
                    await db.commit()

                    # 用首条消息更新会话标题
                    if not session.title:
                        session_obj = (await db.execute(
                            select(ChatSession).where(ChatSession.id == sid)
                        )).scalar_one_or_none()
                        if session_obj and not session_obj.title:
                            session_obj.title = user_content[:50]
                            await db.commit()

                logger.info("回合完成 session=%s, text=%d字, tools=%d",
                            session_id, len(assistant_text), len(all_tool_data))

            except Exception as e:
                logger.exception("Agent error for session %s", session_id)
                await manager.send_json(session_id, {
                    "type": "error",
                    "content": f"AI 处理出错: {e}",
                })

    except WebSocketDisconnect:
        manager.disconnect(session_id)
        logger.info("WS disconnected: session=%s", session_id)
    except Exception:
        logger.exception("WebSocket handler error for session %s", session_id)
        manager.disconnect(session_id)
