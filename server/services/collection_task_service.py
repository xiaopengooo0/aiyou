"""爱游 — 采集任务服务。

CRUD 操作 for CollectionTask:
- list_tasks: 按状态筛选任务列表
- get_task: 获取单个任务
- create_task: 创建任务
- update_task: 更新任务
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.db import CollectionTask
from models.enums import CollectionTaskStatus
from models.schemas import CollectionTaskOut


async def list_tasks(
    status: CollectionTaskStatus | None = None,
    db: AsyncSession = None,
) -> list[CollectionTaskOut]:
    """获取采集任务列表，可按状态筛选。"""
    stmt = select(CollectionTask).order_by(CollectionTask.created_at.desc())
    if status is not None:
        stmt = stmt.where(CollectionTask.status == status)
    result = await db.execute(stmt)
    return [CollectionTaskOut.model_validate(t) for t in result.scalars().all()]


async def get_task(
    task_id: uuid.UUID,
    db: AsyncSession,
) -> CollectionTaskOut | None:
    """按 ID 获取采集任务。"""
    result = await db.execute(
        select(CollectionTask).where(CollectionTask.id == task_id)
    )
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
) -> CollectionTaskOut:
    """创建采集任务。"""
    task = CollectionTask(
        name=name,
        task_type=task_type,
        config=config,
        target_platform=target_platform,
    )
    db.add(task)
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
