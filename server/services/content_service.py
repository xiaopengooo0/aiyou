"""爱游 — 内容/证据服务。"""

from __future__ import annotations

import logging
import uuid

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.db import (
    ContentSource,
    POIContentLink,
    POIRecommendation,
    RecommendedRoute,
    RouteContentLink,
    RouteEvidence,
    RouteEvidenceScore,
    RouteQuality,
    TravelArticle,
    TravelVideo,
)
from models.enums import ContentSourceStatus, ContentSourceType
from models.schemas import (
    ContentSourceOut,
    POIContentLinkOut,
    POIEvidenceOut,
    RouteContentLinkOut,
    RouteEvidenceOut,
    RouteEvidenceScoreOut,
    RouteQualityOut,
    TravelArticleOut,
    TravelVideoOut,
)

logger = logging.getLogger(__name__)


# ────────────────────────────────────────────
# ContentSource
# ────────────────────────────────────────────

async def list_content_sources(
    db: AsyncSession,
    source_type: ContentSourceType | None = None,
    source_status: ContentSourceStatus | None = None,
    query: str | None = None,
    include_inactive: bool = False,
    limit: int = 200,
    offset: int = 0,
) -> list[ContentSourceOut]:
    """按管理端筛选条件获取内容来源；默认保持原有的仅活跃语义。"""
    stmt = select(ContentSource)
    if source_status is not None:
        stmt = stmt.where(ContentSource.status == source_status)
    elif not include_inactive:
        stmt = stmt.where(ContentSource.status == ContentSourceStatus.ACTIVE)
    if source_type is not None:
        stmt = stmt.where(ContentSource.source_type == source_type)
    if query and query.strip():
        pattern = f"%{query.strip()}%"
        stmt = stmt.where(or_(ContentSource.title.ilike(pattern), ContentSource.url.ilike(pattern)))
    result = await db.execute(
        stmt.order_by(ContentSource.created_at.desc()).offset(offset).limit(limit)
    )
    return [ContentSourceOut.model_validate(s) for s in result.scalars().all()]


async def create_content_source(
    url: str,
    title: str,
    source_type: str,
    status: str,
    freshness: str,
    author: str | None,
    published_at: object | None,
    summary: str | None,
    language: str | None,
    extra_metadata: dict | None,
    db: AsyncSession,
) -> ContentSourceOut:
    """创建内容来源。"""
    source = ContentSource(
        url=url,
        title=title,
        source_type=source_type,
        status=status,
        freshness=freshness,
        author=author,
        published_at=published_at,
        summary=summary,
        language=language,
        extra_metadata=extra_metadata,
    )
    db.add(source)
    await db.commit()
    await db.refresh(source)
    return ContentSourceOut.model_validate(source)


async def update_content_source(
    source_id: uuid.UUID,
    update_data: dict,
    db: AsyncSession,
) -> ContentSourceOut | None:
    """更新内容来源。"""
    result = await db.execute(
        select(ContentSource).where(ContentSource.id == source_id)
    )
    source = result.scalar_one_or_none()
    if source is None:
        return None
    for key, value in update_data.items():
        setattr(source, key, value)
    await db.commit()
    await db.refresh(source)
    return ContentSourceOut.model_validate(source)


# ────────────────────────────────────────────
# Articles
# ────────────────────────────────────────────

async def list_articles(
    content_source_id: uuid.UUID | None,
    db: AsyncSession,
) -> list[TravelArticleOut]:
    """获取文章列表，可按来源筛选。"""
    stmt = select(TravelArticle).order_by(TravelArticle.id.desc())
    if content_source_id is not None:
        stmt = stmt.where(TravelArticle.content_source_id == content_source_id)
    result = await db.execute(stmt)
    return [TravelArticleOut.model_validate(a) for a in result.scalars().all()]


# ────────────────────────────────────────────
# Videos
# ────────────────────────────────────────────

async def list_videos(
    content_source_id: uuid.UUID | None,
    db: AsyncSession,
) -> list[TravelVideoOut]:
    """获取视频列表，可按来源筛选。"""
    stmt = select(TravelVideo).order_by(TravelVideo.id.desc())
    if content_source_id is not None:
        stmt = stmt.where(TravelVideo.content_source_id == content_source_id)
    result = await db.execute(stmt)
    return [TravelVideoOut.model_validate(v) for v in result.scalars().all()]


# ────────────────────────────────────────────
# Route Evidence (simple evidence items)
# ────────────────────────────────────────────

async def get_route_evidence(
    route_id: uuid.UUID,
    db: AsyncSession,
) -> list[RouteEvidenceOut] | None:
    """获取推荐路线的证据列表。先验证路线存在，再用 selectinload 获取证据。"""
    result = await db.execute(
        select(RecommendedRoute)
        .options(selectinload(RecommendedRoute.evidence_items))
        .where(RecommendedRoute.id == route_id, RecommendedRoute.is_active == True)
    )
    route = result.scalar_one_or_none()
    if route is None:
        return None
    return [RouteEvidenceOut.model_validate(e) for e in route.evidence_items]


# ────────────────────────────────────────────
# Route Quality
# ────────────────────────────────────────────

async def get_route_quality(
    route_id: uuid.UUID,
    db: AsyncSession,
) -> RouteQualityOut | None:
    """获取推荐路线的质量评分。先验证路线存在，再用 selectinload 获取评分。"""
    result = await db.execute(
        select(RecommendedRoute)
        .options(selectinload(RecommendedRoute.quality))
        .where(RecommendedRoute.id == route_id, RecommendedRoute.is_active == True)
    )
    route = result.scalar_one_or_none()
    if route is None:
        return None
    if route.quality is None:
        return None
    return RouteQualityOut.model_validate(route.quality)


# ────────────────────────────────────────────
# POI Evidence (via POIEvidence on POIRecommendation)
# ────────────────────────────────────────────

async def get_poi_evidence(
    poi_recommendation_id: uuid.UUID,
    db: AsyncSession,
) -> list[POIEvidenceOut] | None:
    """获取 POI 推荐的证据列表。先验证 POI 存在，再用 selectinload 获取证据。"""
    result = await db.execute(
        select(POIRecommendation)
        .options(selectinload(POIRecommendation.evidence_items))
        .where(POIRecommendation.id == poi_recommendation_id)
    )
    poi = result.scalar_one_or_none()
    if poi is None:
        return None
    return [POIEvidenceOut.model_validate(e) for e in poi.evidence_items]


# ────────────────────────────────────────────
# Route Content Links (content sources linked to routes)
# ────────────────────────────────────────────

async def get_route_content_links(
    route_id: uuid.UUID,
    db: AsyncSession,
) -> list[RouteContentLinkOut] | None:
    """获取推荐路线关联的内容来源。"""
    result = await db.execute(
        select(RecommendedRoute)
        .options(selectinload(RecommendedRoute.content_links))
        .where(RecommendedRoute.id == route_id, RecommendedRoute.is_active == True)
    )
    route = result.scalar_one_or_none()
    if route is None:
        return None
    return [RouteContentLinkOut.model_validate(cl) for cl in route.content_links]


# ────────────────────────────────────────────
# Route Evidence Scores
# ────────────────────────────────────────────

async def get_route_evidence_scores(
    route_id: uuid.UUID,
    db: AsyncSession,
) -> list[RouteEvidenceScoreOut] | None:
    """获取推荐路线的证据评分。"""
    result = await db.execute(
        select(RecommendedRoute)
        .options(selectinload(RecommendedRoute.evidence_scores))
        .where(RecommendedRoute.id == route_id, RecommendedRoute.is_active == True)
    )
    route = result.scalar_one_or_none()
    if route is None:
        return None
    return [RouteEvidenceScoreOut.model_validate(s) for s in route.evidence_scores]


# ────────────────────────────────────────────
# POI Content Links (content sources linked to POIs by name)
# ────────────────────────────────────────────

async def list_poi_content_links(
    poi_name: str | None,
    db: AsyncSession,
) -> list[POIContentLinkOut]:
    """获取 POI 内容关联列表，可按 POI 名称筛选。"""
    stmt = select(POIContentLink).order_by(POIContentLink.created_at.desc())
    if poi_name is not None:
        stmt = stmt.where(POIContentLink.poi_name == poi_name)
    result = await db.execute(stmt)
    return [POIContentLinkOut.model_validate(cl) for cl in result.scalars().all()]
