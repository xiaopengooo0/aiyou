"""爱游 — 采集任务 API 路由。"""

from __future__ import annotations

import hashlib
import asyncio
import json
import uuid

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from db.session import AsyncSessionLocal
from models.db import User
from models.enums import CollectionTaskStatus, CollectionTaskType
from models.schemas import (
    CollectionTaskCreate,
    CollectionTaskEventOut,
    CollectionTaskItemOut,
    CollectionTaskOut,
    CollectionTaskRetryRequest,
)
from services.collection_task_service import (
    IdempotencyConflictError,
    create_task,
    get_task,
    list_task_events,
    list_task_items,
    list_tasks,
    request_cancel,
    retry_task,
)

router = APIRouter()


@router.get("/tasks", response_model=list[CollectionTaskOut])
async def get_collection_tasks(
    task_status: CollectionTaskStatus | None = Query(None, alias="status"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[CollectionTaskOut]:
    """获取当前用户的采集任务列表。"""
    return await list_tasks(status=task_status, owner_id=user.id, db=db)


@router.post("/tasks", response_model=CollectionTaskOut, status_code=status.HTTP_202_ACCEPTED)
async def create_collection_task(
    body: CollectionTaskCreate,
    idempotency_key: str | None = Header(None, alias="Idempotency-Key", max_length=200),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CollectionTaskOut:
    """创建持久化任务并立即返回，执行由服务端调度器负责。"""
    canonical_body = json.dumps(
        body.model_dump(mode="json"),
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    )
    request_hash = hashlib.sha256(canonical_body.encode("utf-8")).hexdigest()
    try:
        return await create_task(
            name=body.name,
            task_type=body.task_type,
            config=body.config,
            db=db,
            target_platform=body.target_platform,
            owner_id=user.id,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
        )
    except IdempotencyConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/tasks/{task_id}", response_model=CollectionTaskOut)
async def get_collection_task(
    task_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CollectionTaskOut:
    result = await get_task(task_id, db, owner_id=user.id)
    if result is None:
        raise HTTPException(status_code=404, detail="采集任务不存在")
    return result


@router.get("/tasks/{task_id}/items", response_model=list[CollectionTaskItemOut])
async def get_collection_task_items(
    task_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[CollectionTaskItemOut]:
    result = await list_task_items(task_id, user.id, db)
    if result is None:
        raise HTTPException(status_code=404, detail="采集任务不存在")
    return result


@router.get("/tasks/{task_id}/events", response_model=list[CollectionTaskEventOut])
async def get_collection_task_events(
    task_id: uuid.UUID,
    after_id: int = Query(0, ge=0),
    limit: int = Query(200, ge=1, le=1000),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[CollectionTaskEventOut]:
    """按持久化游标读取事件；SSE 将复用同一游标。"""
    result = await list_task_events(task_id, user.id, db, after_id=after_id, limit=limit)
    if result is None:
        raise HTTPException(status_code=404, detail="采集任务不存在")
    return result


@router.get("/tasks/{task_id}/events/stream")
async def stream_collection_task_events(
    task_id: uuid.UUID,
    request: Request,
    after_id: int = Query(0, ge=0),
    last_event_id: str | None = Header(None, alias="Last-Event-ID"),
    user: User = Depends(get_current_user),
) -> StreamingResponse:
    """使用持久化事件 ID 提供可断点恢复的 SSE。"""
    try:
        header_cursor = int(last_event_id or 0)
    except ValueError:
        header_cursor = 0
    initial_cursor = max(after_id, header_cursor)

    async with AsyncSessionLocal() as check_db:
        if await get_task(task_id, check_db, owner_id=user.id) is None:
            raise HTTPException(status_code=404, detail="采集任务不存在")

    async def event_generator():
        cursor = initial_cursor
        terminal_statuses = {
            CollectionTaskStatus.COMPLETED,
            CollectionTaskStatus.PARTIAL_SUCCESS,
            CollectionTaskStatus.FAILED,
            CollectionTaskStatus.CANCELLED,
        }
        while not await request.is_disconnected():
            async with AsyncSessionLocal() as event_db:
                events = await list_task_events(
                    task_id,
                    user.id,
                    event_db,
                    after_id=cursor,
                    limit=200,
                ) or []
                task = await get_task(task_id, event_db, owner_id=user.id)

            for event in events:
                cursor = event.id
                payload = json.dumps(event.model_dump(mode="json"), ensure_ascii=False)
                yield f"id: {event.id}\nevent: {event.event_type}\ndata: {payload}\n\n"

            if task is None or (task.status in terminal_statuses and not events):
                break
            if not events:
                yield ": heartbeat\n\n"
            await asyncio.sleep(1.0)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.post(
    "/tasks/{task_id}/cancel",
    response_model=CollectionTaskOut,
    status_code=status.HTTP_202_ACCEPTED,
)
async def cancel_collection_task(
    task_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CollectionTaskOut:
    try:
        result = await request_cancel(task_id, user.id, db)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="采集任务不存在")
    return result


@router.post(
    "/tasks/{task_id}/retry",
    response_model=CollectionTaskOut,
    status_code=status.HTTP_202_ACCEPTED,
)
async def retry_collection_task(
    task_id: uuid.UUID,
    body: CollectionTaskRetryRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CollectionTaskOut:
    try:
        result = await retry_task(task_id, user.id, body.mode, db)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="采集任务不存在")
    return result


# ────────────────────────────────────────────
# 搜索发现（兼容入口；S1 调度器完成后只负责入队）
# ────────────────────────────────────────────


@router.post(
    "/discover",
    response_model=CollectionTaskOut,
    status_code=status.HTTP_202_ACCEPTED,
    summary="创建异步搜索发现任务",
)
async def discover_content(
    query: str = Query(..., description="搜索关键词，如'川西自驾攻略'"),
    platforms: list[str] | None = Query(None, description="目标平台列表"),
    time_range: str | None = Query(None, description="时间过滤: day/week/month/year"),
    max_results: int = Query(20, ge=1, le=100, description="每平台最大结果数"),
    extract_facts: bool = Query(True, description="是否执行 LLM 结构化提取"),
    idempotency_key: str | None = Header(None, alias="Idempotency-Key", max_length=200),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CollectionTaskOut:
    """仅持久化任务并立即返回，搜索、提取与入库由 Worker 执行。"""
    from services.search_discovery_service import map_platforms

    mapped_platforms = map_platforms(platforms)
    config = {
        "query": query,
        "platforms": mapped_platforms,
        "time_range": time_range,
        "max_results_per_platform": max_results,
        "extract_facts": extract_facts,
    }
    canonical_config = json.dumps(
        config,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    )
    request_hash = hashlib.sha256(canonical_config.encode("utf-8")).hexdigest()
    try:
        return await create_task(
            name=f"搜索发现: {query}",
            task_type=CollectionTaskType.SEARXNG_SEARCH,
            config=config,
            db=db,
            owner_id=user.id,
            target_platform=",".join(mapped_platforms) if mapped_platforms else None,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
        )
    except IdempotencyConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
