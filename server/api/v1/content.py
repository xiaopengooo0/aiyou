"""爱游 — 内容来源 API 路由。"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timezone

from app.dependencies import get_current_user, get_db
from models.db import ContentFact, User
from models.enums import ContentSourceStatus, ContentSourceType
from models.schemas import (
    ContentSourceCreate,
    ContentSourceOut,
    ContentSourceUpdate,
    ContentFactOut,
    ContentFactReviewRequest,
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


@router.get("/facts", response_model=list[ContentFactOut])
async def get_content_facts(
    content_source_id: uuid.UUID | None = None,
    review_status: str | None = None,
    limit: int = Query(100, ge=1, le=500),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ContentFactOut]:
    stmt = select(ContentFact).order_by(ContentFact.created_at.desc()).limit(limit)
    if content_source_id is not None:
        stmt = stmt.where(ContentFact.content_source_id == content_source_id)
    if review_status is not None:
        stmt = stmt.where(ContentFact.review_status == review_status)
    result = await db.execute(stmt)
    return [ContentFactOut.model_validate(item) for item in result.scalars().all()]


@router.patch("/facts/{fact_id}/review", response_model=ContentFactOut)
async def review_content_fact(
    fact_id: uuid.UUID,
    body: ContentFactReviewRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ContentFactOut:
    fact = await db.get(ContentFact, fact_id)
    if fact is None:
        raise HTTPException(status_code=404, detail="内容事实不存在")
    fact.review_status = body.status
    fact.review_note = body.note
    fact.reviewed_by = user.id
    fact.reviewed_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(fact)
    return ContentFactOut.model_validate(fact)


@router.get("/sources", response_model=list[ContentSourceOut])
async def get_content_sources(
    source_type: ContentSourceType | None = Query(None),
    source_status: ContentSourceStatus | None = Query(None, alias="status"),
    query: str | None = Query(None, max_length=200),
    include_inactive: bool = Query(False),
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ContentSourceOut]:
    """获取内容来源列表，管理端可查询归档和异常来源。"""
    return await list_content_sources(
        db,
        source_type=source_type,
        source_status=source_status,
        query=query,
        include_inactive=include_inactive,
        limit=limit,
        offset=offset,
    )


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
