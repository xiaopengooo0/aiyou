"""爱游 — 采集任务服务。

任务状态只允许由服务端工作流更新。HTTP 层可创建、查询、请求取消和重试。
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.db import CollectionTask, CollectionTaskEvent, CollectionTaskItem
from models.enums import CollectionTaskStatus
from models.schemas import CollectionTaskEventOut, CollectionTaskItemOut, CollectionTaskOut


class IdempotencyConflictError(ValueError):
    """同一幂等键被用于不同请求。"""


async def list_tasks(
    status: CollectionTaskStatus | None = None,
    db: AsyncSession = None,
    owner_id: uuid.UUID | None = None,
) -> list[CollectionTaskOut]:
    """获取采集任务列表，可按状态筛选。"""
    stmt = select(CollectionTask).order_by(CollectionTask.created_at.desc())
    if status is not None:
        stmt = stmt.where(CollectionTask.status == status)
    if owner_id is not None:
        stmt = stmt.where(CollectionTask.owner_id == owner_id)
    result = await db.execute(stmt)
    return [CollectionTaskOut.model_validate(t) for t in result.scalars().all()]


async def get_task(
    task_id: uuid.UUID,
    db: AsyncSession,
    owner_id: uuid.UUID | None = None,
) -> CollectionTaskOut | None:
    """按 ID 获取采集任务。"""
    stmt = select(CollectionTask).where(CollectionTask.id == task_id)
    if owner_id is not None:
        stmt = stmt.where(CollectionTask.owner_id == owner_id)
    result = await db.execute(stmt)
    task = result.scalar_one_or_none()
    if task is None:
        return None
    return CollectionTaskOut.model_validate(task)


async def create_task(
    name: str,
    task_type: str,
    config: dict | None,
    db: AsyncSession,
    target_platform: str | None = None,
    owner_id: uuid.UUID | None = None,
    idempotency_key: str | None = None,
    request_hash: str | None = None,
    parent_task_id: uuid.UUID | None = None,
    retry_mode: str | None = None,
) -> CollectionTaskOut:
    """创建采集任务。"""
    if owner_id is not None and idempotency_key:
        existing_result = await db.execute(
            select(CollectionTask).where(
                CollectionTask.owner_id == owner_id,
                CollectionTask.idempotency_key == idempotency_key,
            )
        )
        existing = existing_result.scalar_one_or_none()
        if existing is not None:
            if existing.request_hash != request_hash:
                raise IdempotencyConflictError("幂等键已用于不同的采集请求")
            return CollectionTaskOut.model_validate(existing)

    task = CollectionTask(
        name=name,
        task_type=task_type,
        config=config,
        target_platform=target_platform,
        owner_id=owner_id,
        idempotency_key=idempotency_key,
        request_hash=request_hash,
        parent_task_id=parent_task_id,
        retry_mode=retry_mode,
    )
    db.add(task)
    await db.flush()
    db.add(CollectionTaskEvent(
        task_id=task.id,
        event_type="task.created",
        stage=task.stage,
        payload={"retry_mode": retry_mode} if retry_mode else None,
    ))
    await db.commit()
    await db.refresh(task)
    return CollectionTaskOut.model_validate(task)


async def update_task(
    task_id: uuid.UUID,
    update_data: dict,
    db: AsyncSession,
) -> CollectionTaskOut | None:
    """更新采集任务。"""
    result = await db.execute(
        select(CollectionTask).where(CollectionTask.id == task_id)
    )
    task = result.scalar_one_or_none()
    if task is None:
        return None
    for key, value in update_data.items():
        setattr(task, key, value)
    await db.commit()
    await db.refresh(task)
    return CollectionTaskOut.model_validate(task)


async def list_task_items(
    task_id: uuid.UUID,
    owner_id: uuid.UUID,
    db: AsyncSession,
) -> list[CollectionTaskItemOut] | None:
    if await get_task(task_id, db, owner_id=owner_id) is None:
        return None
    result = await db.execute(
        select(CollectionTaskItem)
        .where(CollectionTaskItem.task_id == task_id)
        .order_by(CollectionTaskItem.created_at, CollectionTaskItem.id)
    )
    return [CollectionTaskItemOut.model_validate(item) for item in result.scalars().all()]


async def list_task_events(
    task_id: uuid.UUID,
    owner_id: uuid.UUID,
    db: AsyncSession,
    after_id: int = 0,
    limit: int = 200,
) -> list[CollectionTaskEventOut] | None:
    if await get_task(task_id, db, owner_id=owner_id) is None:
        return None
    result = await db.execute(
        select(CollectionTaskEvent)
        .where(
            CollectionTaskEvent.task_id == task_id,
            CollectionTaskEvent.id > after_id,
        )
        .order_by(CollectionTaskEvent.id)
        .limit(limit)
    )
    return [CollectionTaskEventOut.model_validate(event) for event in result.scalars().all()]


async def request_cancel(
    task_id: uuid.UUID,
    owner_id: uuid.UUID,
    db: AsyncSession,
) -> CollectionTaskOut | None:
    result = await db.execute(
        select(CollectionTask).where(
            CollectionTask.id == task_id,
            CollectionTask.owner_id == owner_id,
        )
    )
    task = result.scalar_one_or_none()
    if task is None:
        return None
    if task.status in {
        CollectionTaskStatus.COMPLETED,
        CollectionTaskStatus.FAILED,
        CollectionTaskStatus.CANCELLED,
        CollectionTaskStatus.PARTIAL_SUCCESS,
    }:
        raise ValueError("当前任务状态不允许取消")
    task.cancel_requested_at = datetime.now(timezone.utc)
    db.add(CollectionTaskEvent(
        task_id=task.id,
        event_type="task.cancel_requested",
        stage=task.stage,
    ))
    await db.commit()
    await db.refresh(task)
    return CollectionTaskOut.model_validate(task)


async def retry_task(
    task_id: uuid.UUID,
    owner_id: uuid.UUID,
    retry_mode: str,
    db: AsyncSession,
) -> CollectionTaskOut | None:
    result = await db.execute(
        select(CollectionTask).where(
            CollectionTask.id == task_id,
            CollectionTask.owner_id == owner_id,
        )
    )
    parent = result.scalar_one_or_none()
    if parent is None:
        return None
    if parent.status not in {
        CollectionTaskStatus.FAILED,
        CollectionTaskStatus.CANCELLED,
        CollectionTaskStatus.PARTIAL_SUCCESS,
    }:
        raise ValueError("只有失败、部分成功或已取消任务可以重试")
    child = await create_task(
        name=f"{parent.name}（重试）",
        task_type=parent.task_type,
        config=parent.config,
        target_platform=parent.target_platform,
        owner_id=owner_id,
        parent_task_id=parent.id,
        retry_mode=retry_mode,
        db=db,
    )
    return child
