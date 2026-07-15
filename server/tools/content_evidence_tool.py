"""爱游 — 内容证据搜索工具。

供 PlannerAgent / QAAgent 查找与目的地、路线、POI 相关的文章、视频和链接。
"""

from __future__ import annotations

import json
import logging
from typing import Any

from sqlalchemy import Text, cast, or_, select

from db.session import AsyncSessionLocal
from models.db import (
    ContentSource,
    POIContentLink,
    RouteContentLink,
    TravelArticle,
    TravelVideo,
)
from models.enums import ContentSourceStatus

logger = logging.getLogger(__name__)


async def search_content_evidence(query: str, limit: int = 5) -> str:
    """搜索内容证据：文章、视频、POI/路线关联。

    在 content_sources、travel_articles、travel_videos、poi_content_links
    中按关键词模糊匹配，返回结构化的证据列表。

    Args:
        query: 搜索关键词（如目的地、景点、路线名称）
        limit: 每类最多返回条数

    Returns:
        JSON 字符串，包含 evidence_items 列表
    """
    pattern = f"%{query}%"
    items: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    async with AsyncSessionLocal() as session:
        # ── 1. ContentSources (title / summary ILIKE) ──
        result = await session.execute(
            select(ContentSource)
            .where(
                ContentSource.status == ContentSourceStatus.ACTIVE,
                or_(
                    ContentSource.title.ilike(pattern),
                    ContentSource.summary.ilike(pattern),
                ),
            )
            .order_by(ContentSource.created_at.desc())
            .limit(limit)
        )
        for cs in result.scalars().all():
            seen_urls.add(cs.url)
            items.append(_content_source_item(cs))

        # ── 2. TravelArticles (join content_source, match key_points) ──
        result = await session.execute(
            select(TravelArticle, ContentSource)
            .join(ContentSource, TravelArticle.content_source_id == ContentSource.id)
            .where(
                ContentSource.status == ContentSourceStatus.ACTIVE,
                or_(
                    ContentSource.title.ilike(pattern),
                    ContentSource.summary.ilike(pattern),
                    cast(TravelArticle.key_points, Text).ilike(pattern),
                ),
            )
            .order_by(ContentSource.created_at.desc())
            .limit(limit)
        )
        for article, cs in result.all():
            if cs.url in seen_urls:
                continue
            seen_urls.add(cs.url)
            items.append({
                "source_type": "article",
                "title": cs.title,
                "url": cs.url,
                "author": cs.author,
                "summary": cs.summary,
                "platform": None,
                "relevance": "article_key_points_match",
                "key_points": article.key_points,
            })

        # ── 3. TravelVideos (join content_source, match platform / video_id) ──
        result = await session.execute(
            select(TravelVideo, ContentSource)
            .join(ContentSource, TravelVideo.content_source_id == ContentSource.id)
            .where(
                ContentSource.status == ContentSourceStatus.ACTIVE,
                or_(
                    ContentSource.title.ilike(pattern),
                    ContentSource.summary.ilike(pattern),
                    TravelVideo.platform.ilike(pattern),
                    TravelVideo.video_id.ilike(pattern),
                ),
            )
            .order_by(ContentSource.created_at.desc())
            .limit(limit)
        )
        for video, cs in result.all():
            if cs.url in seen_urls:
                continue
            seen_urls.add(cs.url)
            items.append({
                "source_type": "video",
                "title": cs.title,
                "url": cs.url,
                "author": cs.author,
                "summary": cs.summary,
                "platform": video.platform,
                "relevance": "video_match",
                "key_points": None,
                "video_id": video.video_id,
                "duration_seconds": video.duration_seconds,
            })

        # ── 4. POIContentLinks (match poi_name) ──
        result = await session.execute(
            select(POIContentLink, ContentSource)
            .join(ContentSource, POIContentLink.content_source_id == ContentSource.id)
            .where(
                ContentSource.status == ContentSourceStatus.ACTIVE,
                POIContentLink.poi_name.ilike(pattern),
            )
            .order_by(POIContentLink.created_at.desc())
            .limit(limit)
        )
        for link, cs in result.all():
            if cs.url in seen_urls:
                continue
            seen_urls.add(cs.url)
            items.append({
                "source_type": "poi_link",
                "title": cs.title,
                "url": cs.url,
                "author": cs.author,
                "summary": cs.summary or link.context_snippet,
                "platform": None,
                "relevance": f"poi:{link.poi_name}",
                "key_points": None,
                "poi_name": link.poi_name,
            })

        # ── 5. RouteContentLinks (via content_source title match) ──
        result = await session.execute(
            select(RouteContentLink, ContentSource)
            .join(ContentSource, RouteContentLink.content_source_id == ContentSource.id)
            .where(
                ContentSource.status == ContentSourceStatus.ACTIVE,
                or_(
                    ContentSource.title.ilike(pattern),
                    ContentSource.summary.ilike(pattern),
                ),
            )
            .order_by(RouteContentLink.created_at.desc())
            .limit(limit)
        )
        for link, cs in result.all():
            if cs.url in seen_urls:
                continue
            seen_urls.add(cs.url)
            items.append({
                "source_type": "route_link",
                "title": cs.title,
                "url": cs.url,
                "author": cs.author,
                "summary": cs.summary or link.context_snippet,
                "platform": None,
                "relevance": "route_content_match",
                "key_points": None,
            })

    logger.info(
        "search_content_evidence | query=%s total_items=%s",
        query, len(items),
    )
    if not items:
        return json.dumps(
            {"evidence_items": [], "message": f"未找到与 '{query}' 相关的内容证据"},
            ensure_ascii=False,
        )
    return json.dumps(
        {"evidence_items": items[:limit * 3]},
        ensure_ascii=False,
        default=str,
    )


def _content_source_item(cs: ContentSource) -> dict[str, Any]:
    """将 ContentSource ORM 对象转为统一 evidence dict。"""
    return {
        "source_type": cs.source_type.value if hasattr(cs.source_type, "value") else str(cs.source_type),
        "title": cs.title,
        "url": cs.url,
        "author": cs.author,
        "summary": cs.summary,
        "platform": None,
        "relevance": "content_source_match",
        "key_points": None,
    }


# ── Anthropic Tool Schema ──

SEARCH_CONTENT_EVIDENCE_TOOL_SCHEMA = {
    "type": "object",
    "properties": {
        "query": {
            "type": "string",
            "description": "搜索关键词，如目的地、景点或路线名称",
        },
        "limit": {
            "type": "integer",
            "description": "每类内容最多返回条数",
            "default": 5,
        },
    },
    "required": ["query"],
}
