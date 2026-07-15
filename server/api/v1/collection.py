"""爱游 — 采集任务 API 路由。"""

from __future__ import annotations

import uuid
from typing import Any

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.dependencies import get_current_user, get_db
from models.db import User
from models.enums import CollectionTaskStatus
from models.schemas import (
    CollectionTaskCreate,
    CollectionTaskOut,
    CollectionTaskUpdate,
)
from services.collection_task_service import (
    create_task,
    get_task,
    list_tasks,
    update_task,
)

router = APIRouter()


@router.get("/tasks", response_model=list[CollectionTaskOut])
async def get_collection_tasks(
    task_status: CollectionTaskStatus | None = Query(None, alias="status"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[CollectionTaskOut]:
    """获取采集任务列表。"""
    return await list_tasks(status=task_status, db=db)


@router.post("/tasks", response_model=CollectionTaskOut, status_code=status.HTTP_201_CREATED)
async def create_collection_task(
    body: CollectionTaskCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CollectionTaskOut:
    """创建采集任务。"""
    return await create_task(
        name=body.name,
        task_type=body.task_type,
        config=body.config,
        db=db,
        target_platform=body.target_platform,
    )


@router.get("/tasks/{task_id}", response_model=CollectionTaskOut)
async def get_collection_task(
    task_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CollectionTaskOut:
    """获取单个采集任务。"""
    result = await get_task(uuid.UUID(task_id), db)
    if result is None:
        raise HTTPException(status_code=404, detail="采集任务不存在")
    return result


@router.patch("/tasks/{task_id}", response_model=CollectionTaskOut)
async def update_collection_task(
    task_id: str,
    body: CollectionTaskUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CollectionTaskOut:
    """更新采集任务。"""
    result = await update_task(
        task_id=uuid.UUID(task_id),
        update_data=body.model_dump(exclude_unset=True),
        db=db,
    )
    if result is None:
        raise HTTPException(status_code=404, detail="采集任务不存在")
    return result


# ────────────────────────────────────────────
# 搜索发现
# ────────────────────────────────────────────


@router.post("/discover", summary="搜索发现 + LLM 提取 + 自动入库")
async def discover_content(
    query: str = Query(..., description="搜索关键词，如'川西自驾攻略'"),
    platforms: list[str] | None = Query(None, description="目标平台列表"),
    time_range: str | None = Query(None, description="时间过滤: day/week/month/year"),
    max_results: int = Query(20, ge=1, le=100, description="每平台最大结果数"),
    extract_facts: bool = Query(True, description="是否执行 LLM 结构化提取"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """触发 SearXNG 搜索 + LLM 提取 + 自动入库。"""
    from services.search_discovery_service import SearchDiscoveryService, map_platforms

    # 前端可能传 xhs/bili/dy 等简称，映射为后端键名
    mapped_platforms = map_platforms(platforms)

    try:
        service = SearchDiscoveryService(searxng_url=settings.SEARXNG_URL)
        result = await service.discover_as_task(
            query=query,
            platforms=mapped_platforms,
            time_range=time_range,
            max_results_per_platform=max_results,
            extract_facts=extract_facts,
            db=db,
        )
        return result
    except httpx.ConnectError as e:
        raise HTTPException(
            status_code=503,
            detail=f"SearXNG 服务不可达，请确认已启动: {settings.SEARXNG_URL}",
        ) from e
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"搜索发现失败: {e}") from e
