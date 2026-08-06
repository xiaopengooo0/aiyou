"""爱游 — 内容证据搜索工具。

供 PlannerAgent / QAAgent 查找与目的地、路线、POI 相关的文章、视频和链接。
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from sqlalchemy import Text, cast, or_, select

from db.session import AsyncSessionLocal
from models.db import (
    ContentSource,
    ContentFact,
    POIContentLink,
    RouteContentLink,
    TravelArticle,
    TravelVideo,
)
from models.enums import ContentSourceStatus

logger = logging.getLogger(__name__)


_QUERY_NOISE = (
    "自驾游", "自驾", "旅游", "游玩", "旅行", "攻略", "路线规划", "路线",
    "行程", "避坑", "小众景点", "热门景点", "景点", "推荐", "怎么玩",
)


def _extract_search_terms(query: str, destination: str | None = None) -> list[str]:
    """把自然语言攻略查询降维为可命中采集库的地点/主题词。"""
    candidates: list[str] = []
    if destination and destination.strip():
        candidates.append(destination.strip())

    cleaned = re.sub(r"[一二两三四五六七八九十\d]+天(?:[一二两三四五六七八九十\d]+晚)?", "", query)
    for token in _QUERY_NOISE:
        cleaned = cleaned.replace(token, " ")
    candidates.extend(re.split(r"[\s,，、/|;；:：]+", cleaned))

    terms: list[str] = []
    for candidate in candidates:
        value = candidate.strip()
        if len(value) < 2:
            continue
        variants = [value]
        if value.endswith(("岛", "市", "县")) and len(value) > 2:
            variants.append(value[:-1])
        # “福建平潭”这类省市连写查询，补充末尾常见的 2~4 字目的地词。
        if len(value) >= 4:
            variants.extend(value[-length:] for length in range(2, min(4, len(value)) + 1))
        for variant in variants:
            if len(variant) >= 2 and variant not in terms:
                terms.append(variant)
    return terms or [query.strip()]


def _match_any(terms: list[str], *columns: Any) -> Any:
    return or_(*(
        column.ilike(f"%{term}%")
        for term in terms
        for column in columns
    ))


async def search_content_evidence(
    query: str,
    limit: int = 5,
    destination: str | None = None,
) -> str:
    """搜索内容证据：文章、视频、POI/路线关联。

    在 content_sources、travel_articles、travel_videos、poi_content_links
    中按关键词模糊匹配，返回结构化的证据列表。

    Args:
        query: 搜索关键词（如目的地、景点、路线名称）
        limit: 每类最多返回条数

    Returns:
        JSON 字符串，包含 evidence_items 列表
    """
    terms = _extract_search_terms(query, destination)
    items: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    async with AsyncSessionLocal() as session:
        # ── 1. ContentSources (title / summary ILIKE) ──
        result = await session.execute(
            select(ContentSource)
            .where(
                ContentSource.status == ContentSourceStatus.ACTIVE,
                _match_any(terms, ContentSource.title, ContentSource.summary),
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
                _match_any(
                    terms,
                    ContentSource.title,
                    ContentSource.summary,
                    TravelArticle.body_text,
                    cast(TravelArticle.key_points, Text),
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
                _match_any(
                    terms,
                    ContentSource.title,
                    ContentSource.summary,
                    TravelVideo.transcript,
                    TravelVideo.platform,
                    TravelVideo.video_id,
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
                _match_any(terms, POIContentLink.poi_name, POIContentLink.context_snippet),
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
                _match_any(
                    terms,
                    ContentSource.title,
                    ContentSource.summary,
                    RouteContentLink.context_snippet,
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

        # ── 6. ContentFacts（采集内容已提取的景点/路线/避坑事实） ──
        result = await session.execute(
            select(ContentFact, ContentSource)
            .join(ContentSource, ContentFact.content_source_id == ContentSource.id)
            .where(
                ContentSource.status == ContentSourceStatus.ACTIVE,
                ContentFact.review_status.in_(("accepted", "corrected", "pending")),
                _match_any(
                    terms,
                    ContentFact.subject_name,
                    ContentFact.predicate,
                    cast(ContentFact.value, Text),
                ),
            )
            .order_by(ContentFact.confidence.desc(), ContentFact.created_at.desc())
            .limit(limit * 2)
        )
        for fact, cs in result.all():
            fact_data = {
                "subject_name": fact.subject_name,
                "predicate": fact.predicate,
                "value": fact.value,
                "confidence": float(fact.confidence),
                "review_status": fact.review_status,
            }
            existing_item = next(
                (item for item in items if item.get("url") == cs.url),
                None,
            )
            if existing_item is not None:
                existing_item.setdefault("facts", []).append(fact_data)
                continue
            seen_urls.add(cs.url)
            items.append({
                "source_type": "content_fact",
                "title": cs.title,
                "url": cs.url,
                "author": cs.author,
                "summary": cs.summary,
                "platform": _source_platform(cs),
                "relevance": "content_fact_match",
                "facts": [fact_data],
            })

    logger.info(
        "search_content_evidence | query=%s total_items=%s",
        query, len(items),
    )
    if not items:
        return json.dumps(
            {
                "query": query,
                "query_terms": terms,
                "evidence_items": [],
                "message": f"未找到与 '{query}' 相关的内容证据",
            },
            ensure_ascii=False,
        )
    return json.dumps(
        {"query": query, "query_terms": terms, "evidence_items": items[:limit * 3]},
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
        "platform": _source_platform(cs),
        "relevance": "content_source_match",
        "key_points": None,
    }


def _source_platform(cs: ContentSource) -> str | None:
    metadata = cs.extra_metadata or {}
    return metadata.get("platform") or metadata.get("source_platform")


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
        "destination": {
            "type": "string",
            "description": "明确的目的地名称，用于从自然语言查询中稳定召回采集内容",
        },
    },
    "required": ["query"],
}
