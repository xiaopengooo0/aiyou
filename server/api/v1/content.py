"""爱游 — 内容来源 API 路由。"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from models.db import User
from models.schemas import (
    ContentSourceCreate,
    ContentSourceOut,
    ContentSourceUpdate,
    TravelArticleOut,
    TravelVideoOut,
)
from services.content_service import (
    create_content_source,
    list_articles,
    list_content_sources,
    list_videos,
    update_content_source,
)

router = APIRouter()


@router.get("/sources", response_model=list[ContentSourceOut])
async def get_content_sources(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ContentSourceOut]:
    """获取内容来源列表。"""
    return await list_content_sources(db)


@router.post("/sources", response_model=ContentSourceOut, status_code=status.HTTP_201_CREATED)
async def create_source(
    body: ContentSourceCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ContentSourceOut:
    """创建内容来源。"""
    return await create_content_source(
        url=body.url,
        title=body.title,
        source_type=body.source_type,
        status=body.status,
        freshness=body.freshness,
        author=body.author,
        published_at=body.published_at,
        summary=body.summary,
        language=body.language,
        extra_metadata=body.extra_metadata,
        db=db,
    )


@router.put("/sources/{source_id}", response_model=ContentSourceOut)
async def update_source(
    source_id: str,
    body: ContentSourceUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ContentSourceOut:
    """更新内容来源。"""
    result = await update_content_source(
        source_id=uuid.UUID(source_id),
        update_data=body.model_dump(exclude_unset=True),
        db=db,
    )
    if result is None:
        raise HTTPException(status_code=404, detail="内容来源不存在")
    return result


@router.get("/articles", response_model=list[TravelArticleOut])
async def get_articles(
    content_source_id: uuid.UUID | None = Query(None),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[TravelArticleOut]:
    """获取文章列表，可按内容来源筛选。"""
    return await list_articles(content_source_id, db)


@router.get("/videos", response_model=list[TravelVideoOut])
async def get_videos(
    content_source_id: uuid.UUID | None = Query(None),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[TravelVideoOut]:
    """获取视频列表，可按内容来源筛选。"""
    return await list_videos(content_source_id, db)
