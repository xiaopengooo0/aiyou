"""爱游 — 对话 API 路由。"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from models.db import AgentRun, AgentStep, AgentToolCall, ChatMessage, ChatSession, Trip, User
from models.schemas import (
    ChatMessageOut,
    ChatSessionCreate,
    ChatSessionOut,
    AgentRunDetailOut,
    AgentRunOut,
    AgentStepOut,
    AgentToolCallOut,
    TripDraftConfirmOut,
)
from services.trip_draft_service import TripDraftConflictError, confirm_trip_draft

router = APIRouter()


@router.get("/sessions/{session_id}/runs", response_model=list[AgentRunOut])
async def list_agent_runs(
    session_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[AgentRunOut]:
    result = await db.execute(
        select(AgentRun)
        .where(AgentRun.session_id == session_id, AgentRun.user_id == user.id)
        .order_by(AgentRun.started_at.desc())
    )
    return [AgentRunOut.model_validate(item) for item in result.scalars().all()]


@router.get("/runs/{run_id}", response_model=AgentRunDetailOut)
async def get_agent_run(
    run_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AgentRunDetailOut:
    run_result = await db.execute(
        select(AgentRun).where(AgentRun.id == run_id, AgentRun.user_id == user.id)
    )
    run = run_result.scalar_one_or_none()
    if run is None:
        raise HTTPException(status_code=404, detail="Agent Run 不存在")
    steps = (await db.execute(
        select(AgentStep).where(AgentStep.run_id == run.id).order_by(AgentStep.step_index)
    )).scalars().all()
    tools = (await db.execute(
        select(AgentToolCall).where(AgentToolCall.run_id == run.id).order_by(AgentToolCall.started_at)
    )).scalars().all()
    return AgentRunDetailOut(
        run=AgentRunOut.model_validate(run),
        steps=[AgentStepOut.model_validate(item) for item in steps],
        tool_calls=[AgentToolCallOut.model_validate(item) for item in tools],
    )


@router.post("/drafts/{draft_id}/confirm", response_model=TripDraftConfirmOut)
async def confirm_draft(
    draft_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TripDraftConfirmOut:
    """用户明确确认后，才把 TripDraft 提交为正式行程。"""
    try:
        result = await confirm_trip_draft(draft_id, user.id, db)
    except TripDraftConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="行程草稿不存在")
    return result


@router.get("/sessions", response_model=list[ChatSessionOut])
async def list_sessions(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ChatSessionOut]:
    """获取对话会话列表。"""
    result = await db.execute(
        select(ChatSession)
        .where(ChatSession.user_id == user.id)
        .order_by(ChatSession.created_at.desc())
    )
    return [ChatSessionOut.model_validate(s) for s in result.scalars().all()]


@router.post("/sessions", response_model=ChatSessionOut, status_code=status.HTTP_201_CREATED)
async def create_session(
    body: ChatSessionCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ChatSessionOut:
    """创建对话会话。"""
    if body.trip_id is not None:
        owned_trip = await db.execute(
            select(Trip.id).where(Trip.id == body.trip_id, Trip.user_id == user.id)
        )
        if owned_trip.scalar_one_or_none() is None:
            raise HTTPException(status_code=404, detail="关联行程不存在")
    session = ChatSession(
        user_id=user.id,
        trip_id=body.trip_id,
        title=body.title,
        agent_type=body.agent_type,
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return ChatSessionOut.model_validate(session)


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session(
    session_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    """删除对话会话及其所有消息。"""
    result = await db.execute(
        select(ChatSession).where(
            ChatSession.id == uuid.UUID(session_id),
            ChatSession.user_id == user.id,
        )
    )
    session = result.scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=404, detail="会话不存在")
    await db.delete(session)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch("/sessions/{session_id}", response_model=ChatSessionOut)
async def update_session_title(
    session_id: str,
    title: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ChatSessionOut:
    """更新会话标题。"""
    result = await db.execute(
        select(ChatSession).where(
            ChatSession.id == uuid.UUID(session_id),
            ChatSession.user_id == user.id,
        )
    )
    session = result.scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=404, detail="会话不存在")
    session.title = title
    await db.commit()
    await db.refresh(session)
    return ChatSessionOut.model_validate(session)


@router.get("/sessions/{session_id}/messages", response_model=list[ChatMessageOut])
async def get_messages(
    session_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ChatMessageOut]:
    """获取会话历史消息。"""
    # 验证会话归属
    result = await db.execute(
        select(ChatSession).where(
            ChatSession.id == uuid.UUID(session_id),
            ChatSession.user_id == user.id,
        )
    )
    session = result.scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=404, detail="会话不存在")

    result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.session_id == session.id)
        .order_by(ChatMessage.created_at.asc())
    )
    return [ChatMessageOut.model_validate(m) for m in result.scalars().all()]
