"""爱游 — 内容数据采集服务。

用于后续内容来源采集、整理与入库：
- 来源去重写入
- 文章附属记录写入
- 视频附属记录写入
- 路线 / POI 内容关联写入

当前阶段仅提供最小可复用能力，不负责外部抓取执行。
"""

from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.db import (
    ContentSource,
    POIContentLink,
    RecommendedRoute,
    RouteContentLink,
    TravelArticle,
    TravelVideo,
)
from models.schemas import (
    ContentSourceCreate,
    ContentSourceOut,
    POIContentLinkCreate,
    POIContentLinkOut,
    RouteContentLinkCreate,
    RouteContentLinkOut,
    TravelArticleCreate,
    TravelArticleOut,
    TravelVideoCreate,
    TravelVideoOut,
)


async def get_content_source_by_url(url: str, db: AsyncSession) -> ContentSource | None:
    """按 URL 获取内容来源，用于采集去重。"""
    result = await db.execute(select(ContentSource).where(ContentSource.url == url))
    return result.scalar_one_or_none()


async def collect_content_source(
    body: ContentSourceCreate,
    db: AsyncSession,
) -> ContentSourceOut:
    """采集内容来源。

    规则：
    - 若同 URL 已存在，则按新数据做增量覆盖
    - 若不存在，则直接创建
    """
    existing = await get_content_source_by_url(body.url, db)
    if existing is not None:
        update_data = body.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(existing, key, value)
        await db.commit()
        await db.refresh(existing)
        return ContentSourceOut.model_validate(existing)

    source = ContentSource(**body.model_dump())
    db.add(source)
    await db.commit()
    await db.refresh(source)
    return ContentSourceOut.model_validate(source)


async def collect_article_record(
    body: TravelArticleCreate,
    db: AsyncSession,
) -> TravelArticleOut:
    """为指定内容来源创建或更新文章附属记录。"""
    result = await db.execute(
        select(TravelArticle).where(TravelArticle.content_source_id == body.content_source_id)
    )
    article = result.scalar_one_or_none()

    if article is None:
        article = TravelArticle(**body.model_dump())
        db.add(article)
    else:
        for key, value in body.model_dump(exclude_unset=True).items():
            setattr(article, key, value)

    await db.commit()
    await db.refresh(article)
    return TravelArticleOut.model_validate(article)


async def collect_video_record(
    body: TravelVideoCreate,
    db: AsyncSession,
) -> TravelVideoOut:
    """为指定内容来源创建或更新视频附属记录。"""
    result = await db.execute(
        select(TravelVideo).where(TravelVideo.content_source_id == body.content_source_id)
    )
    video = result.scalar_one_or_none()

    if video is None:
        video = TravelVideo(**body.model_dump())
        db.add(video)
    else:
        for key, value in body.model_dump(exclude_unset=True).items():
            setattr(video, key, value)

    await db.commit()
    await db.refresh(video)
    return TravelVideoOut.model_validate(video)


async def collect_route_content_link(
    body: RouteContentLinkCreate,
    db: AsyncSession,
) -> RouteContentLinkOut:
    """建立内容来源与推荐路线的关联。

    如果相同 `(content_source_id, recommended_route_id)` 已存在，则做覆盖更新。
    """
    route_result = await db.execute(
        select(RecommendedRoute.id).where(RecommendedRoute.id == body.recommended_route_id)
    )
    if route_result.scalar_one_or_none() is None:
        raise ValueError("推荐路线不存在")

    result = await db.execute(
        select(RouteContentLink).where(
            RouteContentLink.content_source_id == body.content_source_id,
            RouteContentLink.recommended_route_id == body.recommended_route_id,
        )
    )
    link = result.scalar_one_or_none()

    if link is None:
        link = RouteContentLink(**body.model_dump())
        db.add(link)
    else:
        for key, value in body.model_dump(exclude_unset=True).items():
            setattr(link, key, value)

    await db.commit()
    await db.refresh(link)
    return RouteContentLinkOut.model_validate(link)


async def collect_poi_content_link(
    body: POIContentLinkCreate,
    db: AsyncSession,
) -> POIContentLinkOut:
    """建立内容来源与 POI 占位实体的关联。

    由于当前没有独立 POI 表，使用 `(content_source_id, poi_name)` 作为最小去重键。
    """
    result = await db.execute(
        select(POIContentLink).where(
            POIContentLink.content_source_id == body.content_source_id,
            POIContentLink.poi_name == body.poi_name,
        )
    )
    link = result.scalar_one_or_none()

    if link is None:
        link = POIContentLink(**body.model_dump())
        db.add(link)
    else:
        update_data = body.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(link, key, value)

    await db.commit()
    await db.refresh(link)
    return POIContentLinkOut.model_validate(link)


async def collect_article_source(
    source_body: ContentSourceCreate,
    article_body: TravelArticleCreate,
    db: AsyncSession,
) -> tuple[ContentSourceOut, TravelArticleOut]:
    """采集文章来源并同步写入文章附属记录。"""
    source_out = await collect_content_source(source_body, db)
    article_payload = article_body.model_copy(update={"content_source_id": source_out.id})
    article_out = await collect_article_record(article_payload, db)
    return source_out, article_out


async def collect_video_source(
    source_body: ContentSourceCreate,
    video_body: TravelVideoCreate,
    db: AsyncSession,
) -> tuple[ContentSourceOut, TravelVideoOut]:
    """采集视频来源并同步写入视频附属记录。"""
    source_out = await collect_content_source(source_body, db)
    video_payload = video_body.model_copy(update={"content_source_id": source_out.id})
    video_out = await collect_video_record(video_payload, db)
    return source_out, video_out


def normalize_relevance_score(value: Decimal | float | str | None) -> Decimal | None:
    """标准化 relevance_score，限制在 [0, 1]。"""
    if value is None:
        return None

    normalized = Decimal(str(value))
    if normalized < Decimal("0"):
        return Decimal("0")
    if normalized > Decimal("1"):
        return Decimal("1")
    return normalized
