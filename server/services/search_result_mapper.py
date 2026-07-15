"""爱游 — 公开搜索结果映射器。

将结构化搜索结果转换为已有的 Create schema 实例，
供后续 collect_* 服务函数消费。

职责边界（v1）：
    - 纯映射 + 标准化，不涉及外部抓取或 NLP 提取
    - 使用占位 UUID 作为 content_source_id，与 import_content.py 模式一致
    - 调用方负责持久化后回填真实 ID
"""

from __future__ import annotations

import datetime
import uuid
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field

from models.enums import ContentSourceType
from models.schemas import (
    ContentSourceCreate,
    POIContentLinkCreate,
    RouteContentLinkCreate,
    TravelArticleCreate,
    TravelVideoCreate,
)
from services.content_collection_service import normalize_relevance_score


# ────────────────────────────────────────────
# 输入数据模型
# ────────────────────────────────────────────

class ArticleData(BaseModel):
    """搜索结果中的文章子数据。"""

    body_text: str | None = None
    word_count: int | None = Field(None, ge=0)
    cover_image_url: str | None = Field(None, max_length=500)
    key_points: list[str] | None = None


class VideoData(BaseModel):
    """搜索结果中的视频子数据。"""

    platform: str | None = Field(None, max_length=50)
    video_id: str | None = Field(None, max_length=200)
    duration_seconds: int | None = Field(None, ge=0)
    thumbnail_url: str | None = Field(None, max_length=500)


class POILinkData(BaseModel):
    """搜索结果中的 POI 关联数据。"""

    poi_name: str = Field(..., max_length=200)
    poi_lat: Decimal | None = None
    poi_lng: Decimal | None = None
    relation: str = "primary"
    relevance_score: Decimal | float | None = None
    context_snippet: str | None = None


class RouteLinkData(BaseModel):
    """搜索结果中的路线关联数据。"""

    recommended_route_id: uuid.UUID
    relation: str = "primary"
    relevance_score: Decimal | float | None = None
    context_snippet: str | None = None


class StructuredSearchResult(BaseModel):
    """单条结构化搜索结果。"""

    url: str = Field(..., max_length=2000)
    title: str = Field(..., max_length=300)
    source_type_hint: str = "article"
    author: str | None = Field(None, max_length=100)
    published_at: datetime.datetime | None = None
    summary: str | None = None
    language: str | None = Field(None, max_length=10)
    extra_metadata: dict[str, Any] | None = None

    article: ArticleData | None = None
    video: VideoData | None = None
    poi_links: list[POILinkData] | None = None
    route_links: list[RouteLinkData] | None = None


# ────────────────────────────────────────────
# 映射结果容器
# ────────────────────────────────────────────

class MappedSearchResult(BaseModel):
    """映射器输出：一组可被 collect_* 函数消费的 Create schema。"""

    source: ContentSourceCreate
    article: TravelArticleCreate | None = None
    video: TravelVideoCreate | None = None
    poi_links: list[POIContentLinkCreate] = []
    route_links: list[RouteContentLinkCreate] = []


# ────────────────────────────────────────────
# 标准化
# ────────────────────────────────────────────

# source_type_hint → ContentSourceType 的别名映射表
_SOURCE_TYPE_ALIASES: dict[str, ContentSourceType] = {
    # 直接匹配枚举值
    **{member.value: member for member in ContentSourceType},
    # 常见别名
    "news": ContentSourceType.ARTICLE,
    "guide": ContentSourceType.ARTICLE,
    "post": ContentSourceType.BLOG,
    "weibo": ContentSourceType.SOCIAL,
    "douyin": ContentSourceType.VIDEO,
    "tiktok": ContentSourceType.VIDEO,
    "youtube": ContentSourceType.VIDEO,
    "bilibili": ContentSourceType.VIDEO,
    "xhs": ContentSourceType.SOCIAL,
    "xiaohongshu": ContentSourceType.SOCIAL,
    "weixin": ContentSourceType.SOCIAL,
    "wechat": ContentSourceType.SOCIAL,
    "government": ContentSourceType.OFFICIAL,
    "gov": ContentSourceType.OFFICIAL,
    "scenic": ContentSourceType.OFFICIAL,
}

# 关联关系别名映射
_RELATION_ALIASES: dict[str, str] = {
    "primary": "primary",
    "main": "primary",
    "supplementary": "supplementary",
    "secondary": "supplementary",
    "additional": "supplementary",
    "inspiration": "inspiration",
    "inspire": "inspiration",
    "warning": "warning",
    "caution": "warning",
    "negative": "warning",
}

_DEFAULT_SOURCE_TYPE = ContentSourceType.ARTICLE


def normalize_source_type(hint: str) -> ContentSourceType:
    """将 source_type_hint 标准化为 ContentSourceType 枚举值。

    不区分大小写；无法匹配时回退到 ARTICLE。
    """
    key = hint.strip().lower()
    return _SOURCE_TYPE_ALIASES.get(key, _DEFAULT_SOURCE_TYPE)


def _normalize_relation(hint: str) -> str:
    """将关联关系 hint 标准化为合法枚举值字符串。"""
    key = hint.strip().lower()
    return _RELATION_ALIASES.get(key, "primary")


def _placeholder_uuid() -> uuid.UUID:
    """生成占位 UUID，与 import_content.source_out_id_placeholder 模式一致。

    collect_article_source / collect_video_source / collect_*_content_link
    在持久化后会回填真实 content_source_id。
    """
    return uuid.uuid4()


# ────────────────────────────────────────────
# 主映射函数
# ────────────────────────────────────────────

def map_search_result(item: StructuredSearchResult) -> MappedSearchResult:
    """将单条结构化搜索结果映射为 Create schema 集合。

    规则：
        1. source_type_hint → ContentSourceType 标准化
        2. 如果 article 子数据存在，生成 TravelArticleCreate
        3. 如果 video 子数据存在，生成 TravelVideoCreate
        4. POI / 路线链接使用占位 content_source_id，relevance_score 经过 clamping
        5. 若 source_type_hint 为 video 但未提供 video 子数据，
           仍按 VIDEO 类型创建 source（仅不含附属记录）
    """
    source_type = normalize_source_type(item.source_type_hint)
    placeholder_id = _placeholder_uuid()

    source = ContentSourceCreate(
        url=item.url,
        title=item.title,
        source_type=source_type,
        author=item.author,
        published_at=item.published_at,
        summary=item.summary,
        language=item.language,
        extra_metadata=item.extra_metadata,
    )

    # ── 文章附属 ──
    article: TravelArticleCreate | None = None
    if item.article is not None:
        article = TravelArticleCreate(
            content_source_id=placeholder_id,
            body_text=item.article.body_text,
            word_count=item.article.word_count,
            cover_image_url=item.article.cover_image_url,
            key_points=item.article.key_points,
        )

    # ── 视频附属 ──
    video: TravelVideoCreate | None = None
    if item.video is not None:
        video = TravelVideoCreate(
            content_source_id=placeholder_id,
            platform=item.video.platform,
            video_id=item.video.video_id,
            duration_seconds=item.video.duration_seconds,
            thumbnail_url=item.video.thumbnail_url,
        )

    # ── POI 关联 ──
    poi_links: list[POIContentLinkCreate] = []
    if item.poi_links:
        for link_data in item.poi_links:
            poi_links.append(
                POIContentLinkCreate(
                    content_source_id=placeholder_id,
                    poi_name=link_data.poi_name,
                    poi_lat=link_data.poi_lat,
                    poi_lng=link_data.poi_lng,
                    relation=_normalize_relation(link_data.relation),
                    relevance_score=normalize_relevance_score(link_data.relevance_score),
                    context_snippet=link_data.context_snippet,
                )
            )

    # ── 路线关联 ──
    route_links: list[RouteContentLinkCreate] = []
    if item.route_links:
        for link_data in item.route_links:
            route_links.append(
                RouteContentLinkCreate(
                    content_source_id=placeholder_id,
                    recommended_route_id=link_data.recommended_route_id,
                    relation=_normalize_relation(link_data.relation),
                    relevance_score=normalize_relevance_score(link_data.relevance_score),
                    context_snippet=link_data.context_snippet,
                )
            )

    return MappedSearchResult(
        source=source,
        article=article,
        video=video,
        poi_links=poi_links,
        route_links=route_links,
    )


def map_search_results(items: list[StructuredSearchResult]) -> list[MappedSearchResult]:
    """批量映射搜索结果。"""
    return [map_search_result(item) for item in items]
