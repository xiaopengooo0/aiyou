"""爱游 — Pydantic 请求/响应 Schema。"""

from __future__ import annotations

import datetime
import decimal
import uuid
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from models.enums import (
    AgentType,
    ChatRole,
    CollectionTaskStatus,
    CollectionTaskType,
    ContentFreshness,
    ContentRelation,
    ContentSourceStatus,
    ContentSourceType,
    EvidenceType,
    POIType,
    RoadPreference,
    RoadbookStyle,
    TripStatus,
    VehicleType,
    VideoExtractionStatus,
)


# ────────────────────────────────────────────
# 通用
# ────────────────────────────────────────────

class ErrorResponse(BaseModel):
    code: int
    message: str
    detail: Any = None


class PaginatedResponse(BaseModel):
    items: list[Any]
    total: int
    page: int
    page_size: int


# ────────────────────────────────────────────
# 认证
# ────────────────────────────────────────────

class SMSRequest(BaseModel):
    phone: str = Field(..., pattern=r"^1[3-9]\d{9}$")


class LoginRequest(BaseModel):
    phone: str = Field(..., pattern=r"^1[3-9]\d{9}$")
    code: str = Field(..., min_length=4, max_length=6)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


# ────────────────────────────────────────────
# 用户
# ────────────────────────────────────────────

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    phone: str
    nickname: str | None = None
    avatar_url: str | None = None
    created_at: datetime.datetime | None = None


class UserUpdate(BaseModel):
    nickname: str | None = None
    avatar_url: str | None = None


# ────────────────────────────────────────────
# 用户偏好
# ────────────────────────────────────────────

class PreferenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    daily_max_distance: int = 400
    daily_max_drive_hours: float = 6.0
    road_preference: RoadPreference = RoadPreference.ANY
    interest_tags: list[str] | None = None


class PreferenceUpdate(BaseModel):
    daily_max_distance: int | None = Field(None, ge=100, le=1000)
    daily_max_drive_hours: float | None = Field(None, ge=1.0, le=16.0)
    road_preference: RoadPreference | None = None
    interest_tags: list[str] | None = None


# ────────────────────────────────────────────
# 车辆
# ────────────────────────────────────────────

class VehicleCreate(BaseModel):
    type: VehicleType
    brand: str | None = None
    model: str | None = None
    range_km: int | None = Field(None, ge=50)
    is_default: bool = False


class VehicleUpdate(BaseModel):
    type: VehicleType | None = None
    brand: str | None = None
    model: str | None = None
    range_km: int | None = Field(None, ge=50)
    is_default: bool | None = None


class VehicleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    type: VehicleType
    brand: str | None = None
    model: str | None = None
    range_km: int | None = None
    is_default: bool = False


# ────────────────────────────────────────────
# 行程
# ────────────────────────────────────────────

class TripCreate(BaseModel):
    title: str = Field(..., max_length=100)
    origin_name: str = Field(..., max_length=100)
    origin_lat: decimal.Decimal | None = None
    origin_lng: decimal.Decimal | None = None
    destination_name: str = Field(..., max_length=100)
    destination_lat: decimal.Decimal | None = None
    destination_lng: decimal.Decimal | None = None
    start_date: datetime.date | None = None
    end_date: datetime.date | None = None
    budget: decimal.Decimal | None = None
    constraints: dict[str, Any] | None = None


class TripUpdate(BaseModel):
    title: str | None = Field(None, max_length=100)
    start_date: datetime.date | None = None
    end_date: datetime.date | None = None
    budget: decimal.Decimal | None = None
    status: TripStatus | None = None
    constraints: dict[str, Any] | None = None
    raw_plan: dict[str, Any] | None = None


class POIOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    type: POIType
    lat: decimal.Decimal | None = None
    lng: decimal.Decimal | None = None
    rating: decimal.Decimal | None = None
    description: str | None = None
    detour_distance_km: int | None = None


class TripSegmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    segment_index: int
    origin_name: str
    origin_lat: decimal.Decimal | None = None
    origin_lng: decimal.Decimal | None = None
    destination_name: str
    destination_lat: decimal.Decimal | None = None
    destination_lng: decimal.Decimal | None = None
    distance_km: int | None = None
    duration_minutes: int | None = None
    route_polyline: str | None = None
    notes: str | None = None
    poi_recommendations: list[POIOut] | None = None


class TripDayOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    day_index: int
    date: datetime.date | None = None
    summary: str | None = None
    total_distance_km: int | None = None
    total_duration_hours: float | None = None
    stay_city: str | None = None
    segments: list[TripSegmentOut] | None = None


class TripOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    origin_name: str
    destination_name: str
    start_date: datetime.date | None = None
    end_date: datetime.date | None = None
    total_distance_km: int | None = None
    total_duration_hours: float | None = None
    budget: decimal.Decimal | None = None
    status: TripStatus
    created_at: datetime.datetime | None = None


class TripDetailOut(TripOut):
    """行程详情，包含每日行程和路段。"""
    origin_lat: decimal.Decimal | None = None
    origin_lng: decimal.Decimal | None = None
    destination_lat: decimal.Decimal | None = None
    destination_lng: decimal.Decimal | None = None
    constraints: dict[str, Any] | None = None
    days: list[TripDayOut] | None = None


# ────────────────────────────────────────────
# 路书
# ────────────────────────────────────────────

class RoadbookGenerateRequest(BaseModel):
    style: RoadbookStyle = RoadbookStyle.PRACTICAL


class RoadbookSegmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    content: str | None = None
    tips: str | None = None


class RoadbookOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    trip_id: uuid.UUID
    style: RoadbookStyle
    created_at: datetime.datetime | None = None
    segments: list[RoadbookSegmentOut] | None = None


# ────────────────────────────────────────────
# 对话
# ────────────────────────────────────────────

class ChatSessionCreate(BaseModel):
    trip_id: uuid.UUID | None = None
    agent_type: AgentType = AgentType.PLANNER
    title: str | None = None


class ChatSessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    trip_id: uuid.UUID | None = None
    title: str | None = None
    agent_type: AgentType
    created_at: datetime.datetime | None = None


class ChatMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    role: ChatRole
    content: str
    tool_calls: dict[str, Any] | None = None
    created_at: datetime.datetime | None = None


# ────────────────────────────────────────────
# WebSocket
# ────────────────────────────────────────────

class WSMessage(BaseModel):
    """客户端→服务端 WebSocket 消息。"""
    type: str  # "message"
    content: str


# ────────────────────────────────────────────
# 推荐路线
# ────────────────────────────────────────────

class RecommendedRouteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    subtitle: str | None = None
    origin_name: str
    destination_name: str
    origin_lat: decimal.Decimal | None = None
    origin_lng: decimal.Decimal | None = None
    destination_lat: decimal.Decimal | None = None
    destination_lng: decimal.Decimal | None = None
    total_distance_km: int | None = None
    total_days: int | None = None
    cover_image: str | None = None
    highlights: list[str] | None = None
    tags: list[str] | None = None
    description: str | None = None
    polyline: str | None = None


# ────────────────────────────────────────────
# 路线证据（旧模型）
# ────────────────────────────────────────────

class RouteEvidenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    recommended_route_id: uuid.UUID
    title: str
    summary: str | None = None
    source_url: str | None = None
    source_name: str | None = None
    evidence_type: EvidenceType
    created_at: datetime.datetime | None = None


# ────────────────────────────────────────────
# POI 证据
# ────────────────────────────────────────────

class POIEvidenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    poi_recommendation_id: uuid.UUID
    title: str
    summary: str | None = None
    source_url: str | None = None
    source_name: str | None = None
    evidence_type: EvidenceType
    created_at: datetime.datetime | None = None


# ────────────────────────────────────────────
# 路线质量
# ────────────────────────────────────────────

class RouteQualityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    recommended_route_id: uuid.UUID
    overall_score: decimal.Decimal | None = None
    scenery_score: decimal.Decimal | None = None
    road_condition_score: decimal.Decimal | None = None
    safety_score: decimal.Decimal | None = None
    review_count: int = 0
    summary: str | None = None
    updated_at: datetime.datetime | None = None


# ────────────────────────────────────────────
# 内容来源
# ────────────────────────────────────────────

class ContentSourceCreate(BaseModel):
    url: str = Field(..., max_length=2000)
    title: str = Field(..., max_length=300)
    source_type: ContentSourceType
    status: ContentSourceStatus = ContentSourceStatus.ACTIVE
    freshness: ContentFreshness = ContentFreshness.FRESH
    author: str | None = Field(None, max_length=100)
    published_at: datetime.datetime | None = None
    summary: str | None = None
    language: str | None = Field(None, max_length=10)
    extra_metadata: dict[str, Any] | None = None


class ContentSourceUpdate(BaseModel):
    title: str | None = Field(None, max_length=300)
    status: ContentSourceStatus | None = None
    freshness: ContentFreshness | None = None
    author: str | None = Field(None, max_length=100)
    published_at: datetime.datetime | None = None
    summary: str | None = None
    language: str | None = Field(None, max_length=10)
    extra_metadata: dict[str, Any] | None = None


class ContentSourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    url: str
    title: str
    source_type: ContentSourceType
    status: ContentSourceStatus
    freshness: ContentFreshness
    author: str | None = None
    published_at: datetime.datetime | None = None
    fetched_at: datetime.datetime | None = None
    summary: str | None = None
    language: str | None = None
    extra_metadata: dict[str, Any] | None = None
    created_at: datetime.datetime | None = None
    updated_at: datetime.datetime | None = None


# ────────────────────────────────────────────
# 文章
# ────────────────────────────────────────────

class TravelArticleCreate(BaseModel):
    content_source_id: uuid.UUID
    body_text: str | None = None
    word_count: int | None = Field(None, ge=0)
    cover_image_url: str | None = Field(None, max_length=500)
    key_points: list[str] | None = None


class TravelArticleUpdate(BaseModel):
    body_text: str | None = None
    word_count: int | None = Field(None, ge=0)
    cover_image_url: str | None = Field(None, max_length=500)
    key_points: list[str] | None = None


class TravelArticleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    content_source_id: uuid.UUID
    body_text: str | None = None
    word_count: int | None = None
    cover_image_url: str | None = None
    key_points: list[str] | None = None


# ────────────────────────────────────────────
# 视频
# ────────────────────────────────────────────

class TravelVideoCreate(BaseModel):
    content_source_id: uuid.UUID
    platform: str | None = Field(None, max_length=50)
    video_id: str | None = Field(None, max_length=200)
    duration_seconds: int | None = Field(None, ge=0)
    thumbnail_url: str | None = Field(None, max_length=500)
    extraction_status: VideoExtractionStatus = VideoExtractionStatus.PENDING


class TravelVideoUpdate(BaseModel):
    platform: str | None = Field(None, max_length=50)
    video_id: str | None = Field(None, max_length=200)
    duration_seconds: int | None = Field(None, ge=0)
    thumbnail_url: str | None = Field(None, max_length=500)
    extraction_status: VideoExtractionStatus | None = None
    transcript: str | None = None
    key_frames: list[dict[str, Any]] | None = None


class TravelVideoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    content_source_id: uuid.UUID
    platform: str | None = None
    video_id: str | None = None
    duration_seconds: int | None = None
    thumbnail_url: str | None = None
    extraction_status: VideoExtractionStatus
    transcript: str | None = None
    key_frames: list[dict[str, Any]] | None = None


class ContentFactOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    content_source_id: uuid.UUID
    content_version_id: uuid.UUID
    subject_type: str
    subject_name: str
    predicate: str
    value: dict[str, Any]
    confidence: decimal.Decimal
    observed_at: datetime.datetime
    valid_until: datetime.datetime | None = None
    extractor: str
    prompt_version: str
    review_status: str
    reviewed_by: uuid.UUID | None = None
    reviewed_at: datetime.datetime | None = None
    review_note: str | None = None
    created_at: datetime.datetime | None = None


class ContentFactReviewRequest(BaseModel):
    status: str = Field(..., pattern="^(accepted|rejected|corrected|expired)$")
    note: str | None = Field(None, max_length=2000)


# ────────────────────────────────────────────
# POI 证据
# ────────────────────────────────────────────

class POIContentLinkCreate(BaseModel):
    content_source_id: uuid.UUID
    poi_name: str = Field(..., max_length=200)
    poi_lat: decimal.Decimal | None = None
    poi_lng: decimal.Decimal | None = None
    relation: ContentRelation = ContentRelation.PRIMARY
    relevance_score: decimal.Decimal | None = Field(None, ge=0, le=1)
    context_snippet: str | None = None


class POIContentLinkUpdate(BaseModel):
    relation: ContentRelation | None = None
    relevance_score: decimal.Decimal | None = Field(None, ge=0, le=1)
    context_snippet: str | None = None


class POIContentLinkOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    content_source_id: uuid.UUID
    poi_name: str
    poi_lat: decimal.Decimal | None = None
    poi_lng: decimal.Decimal | None = None
    relation: ContentRelation
    relevance_score: decimal.Decimal | None = None
    context_snippet: str | None = None
    created_at: datetime.datetime | None = None


# ────────────────────────────────────────────
# 路线证据
# ────────────────────────────────────────────

class RouteContentLinkCreate(BaseModel):
    content_source_id: uuid.UUID
    recommended_route_id: uuid.UUID
    relation: ContentRelation = ContentRelation.PRIMARY
    relevance_score: decimal.Decimal | None = Field(None, ge=0, le=1)
    context_snippet: str | None = None


class RouteContentLinkUpdate(BaseModel):
    relation: ContentRelation | None = None
    relevance_score: decimal.Decimal | None = Field(None, ge=0, le=1)
    context_snippet: str | None = None


class RouteContentLinkOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    content_source_id: uuid.UUID
    recommended_route_id: uuid.UUID
    relation: ContentRelation
    relevance_score: decimal.Decimal | None = None
    context_snippet: str | None = None
    created_at: datetime.datetime | None = None


# ────────────────────────────────────────────
# 路线质量评分
# ────────────────────────────────────────────

class RouteEvidenceScoreCreate(BaseModel):
    recommended_route_id: uuid.UUID
    source_diversity: decimal.Decimal | None = Field(None, ge=0, le=1)
    content_freshness: decimal.Decimal | None = Field(None, ge=0, le=1)
    coverage_score: decimal.Decimal | None = Field(None, ge=0, le=1)
    overall_score: decimal.Decimal | None = Field(None, ge=0, le=1)
    scoring_metadata: dict[str, Any] | None = None


class RouteEvidenceScoreUpdate(BaseModel):
    source_diversity: decimal.Decimal | None = Field(None, ge=0, le=1)
    content_freshness: decimal.Decimal | None = Field(None, ge=0, le=1)
    coverage_score: decimal.Decimal | None = Field(None, ge=0, le=1)
    overall_score: decimal.Decimal | None = Field(None, ge=0, le=1)
    scoring_metadata: dict[str, Any] | None = None


class RouteEvidenceScoreOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    recommended_route_id: uuid.UUID
    source_diversity: decimal.Decimal | None = None
    content_freshness: decimal.Decimal | None = None
    coverage_score: decimal.Decimal | None = None
    overall_score: decimal.Decimal | None = None
    scoring_metadata: dict[str, Any] | None = None
    scored_at: datetime.datetime | None = None


# ────────────────────────────────────────────
# 采集任务
# ────────────────────────────────────────────

class CollectionTaskCreate(BaseModel):
    name: str = Field(..., max_length=200)
    task_type: CollectionTaskType = CollectionTaskType.MANUAL
    target_platform: str | None = Field(None, max_length=50)
    config: dict[str, Any] | None = None


class CollectionTaskUpdate(BaseModel):
    name: str | None = Field(None, max_length=200)
    status: CollectionTaskStatus | None = None
    target_platform: str | None = Field(None, max_length=50)
    config: dict[str, Any] | None = None
    result_summary: str | None = None
    error_message: str | None = None
    started_at: datetime.datetime | None = None
    completed_at: datetime.datetime | None = None


class CollectionTaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    owner_id: uuid.UUID | None = None
    name: str
    task_type: CollectionTaskType
    status: CollectionTaskStatus
    stage: str = "planning"
    progress: int = 0
    target_platform: str | None = None
    config: dict[str, Any] | None = None
    idempotency_key: str | None = None
    parent_task_id: uuid.UUID | None = None
    retry_mode: str | None = None
    total_count: int = 0
    success_count: int = 0
    failed_count: int = 0
    skipped_count: int = 0
    degraded_count: int = 0
    result_summary: str | None = None
    error_message: str | None = None
    started_at: datetime.datetime | None = None
    completed_at: datetime.datetime | None = None
    created_at: datetime.datetime | None = None


class TripDraftOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    session_id: uuid.UUID
    status: str
    trip_input: dict[str, Any]
    validation: dict[str, Any]
    confirmed_trip_id: uuid.UUID | None = None
    created_at: datetime.datetime | None = None
    confirmed_at: datetime.datetime | None = None


class TripDraftConfirmOut(BaseModel):
    draft_id: uuid.UUID
    trip_id: uuid.UUID
    status: str = "confirmed"


class AgentRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    session_id: uuid.UUID
    agent_type: str
    status: str
    model_id: str
    max_steps: int
    timeout_seconds: decimal.Decimal
    step_count: int
    error_code: str | None = None
    started_at: datetime.datetime | None = None
    completed_at: datetime.datetime | None = None


class AgentStepOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    run_id: uuid.UUID
    step_index: int
    status: str
    started_at: datetime.datetime | None = None
    completed_at: datetime.datetime | None = None


class AgentToolCallOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    run_id: uuid.UUID
    step_id: uuid.UUID | None = None
    call_id: str
    tool_name: str
    tool_version: str
    risk_level: str
    status: str
    input_data: dict[str, Any] | None = None
    output_text: str | None = None
    result_code: str | None = None
    retryable: bool
    duration_ms: int | None = None
    started_at: datetime.datetime | None = None
    completed_at: datetime.datetime | None = None


class AgentRunDetailOut(BaseModel):
    run: AgentRunOut
    steps: list[AgentStepOut]
    tool_calls: list[AgentToolCallOut]
    updated_at: datetime.datetime | None = None


class CollectionTaskRetryRequest(BaseModel):
    mode: str = Field("failed_items", pattern="^(failed_items|all)$")


class CollectionTaskItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    task_id: uuid.UUID
    source_url: str
    normalized_url: str
    platform: str | None = None
    stage: str
    status: str
    attempt_count: int
    last_error: str | None = None
    content_source_id: uuid.UUID | None = None
    result_metadata: dict[str, Any] | None = None
    started_at: datetime.datetime | None = None
    completed_at: datetime.datetime | None = None
    created_at: datetime.datetime | None = None
    updated_at: datetime.datetime | None = None


class CollectionTaskEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: uuid.UUID
    event_type: str
    stage: str | None = None
    payload: dict[str, Any] | None = None
    created_at: datetime.datetime | None = None
