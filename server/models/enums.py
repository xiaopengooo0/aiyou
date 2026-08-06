"""爱游 — 全局枚举定义。"""

from __future__ import annotations

import enum


class VehicleType(str, enum.Enum):
    """车辆类型。"""
    OIL = "oil"
    ELECTRIC = "electric"
    HYBRID = "hybrid"


class RoadPreference(str, enum.Enum):
    """道路偏好。"""
    HIGHWAY = "highway"
    NATIONAL = "national"
    ANY = "any"


class TripStatus(str, enum.Enum):
    """行程状态。"""
    DRAFT = "draft"
    CONFIRMED = "confirmed"
    ONGOING = "ongoing"
    COMPLETED = "completed"


class POIType(str, enum.Enum):
    """POI 类型。"""
    GAS_STATION = "gas_station"
    CHARGING = "charging"
    RESTAURANT = "restaurant"
    ATTRACTION = "attraction"
    SERVICE_AREA = "service_area"
    RESTROOM = "restroom"


class RoadbookStyle(str, enum.Enum):
    """路书风格。"""
    PRACTICAL = "practical"
    LITERARY = "literary"
    FUN = "fun"


class AgentType(str, enum.Enum):
    """Agent 类型。"""
    PLANNER = "planner"
    ROADBOOK = "roadbook"
    QA = "qa"


class ChatRole(str, enum.Enum):
    """对话角色。"""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class EvidenceType(str, enum.Enum):
    """证据类型。"""
    REVIEW = "review"
    GUIDE = "guide"
    OFFICIAL = "official"


# ────────────────────────────────────────────
# 内容 / 证据
# ────────────────────────────────────────────

class ContentSourceType(str, enum.Enum):
    """内容来源类型。"""
    OFFICIAL = "official"
    ARTICLE = "article"
    VIDEO = "video"
    BLOG = "blog"
    SOCIAL = "social"
    MIXED = "mixed"
    SEARCH_RESULT = "search_result"


class ContentSourceStatus(str, enum.Enum):
    """内容来源状态。"""
    ACTIVE = "active"
    ARCHIVED = "archived"
    BROKEN = "broken"


class ContentFreshness(str, enum.Enum):
    """内容新鲜度。"""
    FRESH = "fresh"
    STALE = "stale"
    OUTDATED = "outdated"


class ContentRelation(str, enum.Enum):
    """内容关联类型。"""
    PRIMARY = "primary"
    SUPPLEMENTARY = "supplementary"
    INSPIRATION = "inspiration"
    WARNING = "warning"


class VideoExtractionStatus(str, enum.Enum):
    """视频提取状态。"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


# ────────────────────────────────────────────
# 采集任务
# ────────────────────────────────────────────

class CollectionTaskType(str, enum.Enum):
    """采集任务类型。"""
    MANUAL = "manual"
    URL_FETCH = "url_fetch"
    BATCH_IMPORT = "batch_import"
    SEARXNG_SEARCH = "searxng_search"
    MCP_CRAWL = "mcp_crawl"


class CollectionTaskStatus(str, enum.Enum):
    """采集任务状态。"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    PARTIAL_SUCCESS = "partial_success"
    FAILED = "failed"
    CANCELLED = "cancelled"
