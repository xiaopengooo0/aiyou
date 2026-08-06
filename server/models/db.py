"""爱游 — SQLAlchemy ORM 模型。"""

from __future__ import annotations

import uuid
from datetime import datetime, date
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.session import Base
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
# 用户 & 偏好
# ────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4,
    )
    phone: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    nickname: Mapped[str | None] = mapped_column(String(50))
    avatar_url: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(),
    )

    # relationships
    vehicles: Mapped[list[Vehicle]] = relationship(
        back_populates="user", cascade="all, delete-orphan",
    )
    preference: Mapped[UserPreference | None] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan",
    )
    trips: Mapped[list[Trip]] = relationship(
        back_populates="user", cascade="all, delete-orphan",
    )
    chat_sessions: Mapped[list[ChatSession]] = relationship(
        back_populates="user", cascade="all, delete-orphan",
    )


class Vehicle(Base):
    __tablename__ = "vehicles"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    type: Mapped[VehicleType] = mapped_column(Enum(VehicleType, values_callable=lambda x: [e.value for e in x]))
    brand: Mapped[str | None] = mapped_column(String(50))
    model: Mapped[str | None] = mapped_column(String(50))
    range_km: Mapped[int | None] = mapped_column(Integer)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)

    user: Mapped[User] = relationship(back_populates="vehicles")


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id"), unique=True,
    )
    daily_max_distance: Mapped[int] = mapped_column(Integer, default=400)
    daily_max_drive_hours: Mapped[float] = mapped_column(Numeric(4, 1), default=6.0)
    road_preference: Mapped[RoadPreference] = mapped_column(
        Enum(RoadPreference, values_callable=lambda x: [e.value for e in x]), default=RoadPreference.ANY,
    )
    interest_tags: Mapped[dict | None] = mapped_column(JSONB, default=list)

    user: Mapped[User] = relationship(back_populates="preference")


# ────────────────────────────────────────────
# 行程
# ────────────────────────────────────────────

class Trip(Base):
    __tablename__ = "trips"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    title: Mapped[str] = mapped_column(String(100))
    origin_name: Mapped[str] = mapped_column(String(100))
    origin_lat: Mapped[Decimal | None] = mapped_column(Numeric(10, 7))
    origin_lng: Mapped[Decimal | None] = mapped_column(Numeric(10, 7))
    destination_name: Mapped[str] = mapped_column(String(100))
    destination_lat: Mapped[Decimal | None] = mapped_column(Numeric(10, 7))
    destination_lng: Mapped[Decimal | None] = mapped_column(Numeric(10, 7))
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    total_distance_km: Mapped[int | None] = mapped_column(Integer)
    total_duration_hours: Mapped[float | None] = mapped_column(Numeric(6, 1))
    budget: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    status: Mapped[TripStatus] = mapped_column(
        Enum(TripStatus, values_callable=lambda x: [e.value for e in x]), default=TripStatus.DRAFT,
    )
    constraints: Mapped[dict | None] = mapped_column(JSONB)
    raw_plan: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(),
    )

    user: Mapped[User] = relationship(back_populates="trips")
    days: Mapped[list[TripDay]] = relationship(
        back_populates="trip", cascade="all, delete-orphan", order_by="TripDay.day_index",
    )
    roadbook_rel: Mapped[Roadbook | None] = relationship(
        back_populates="trip", uselist=False, cascade="all, delete-orphan",
    )
    chat_sessions: Mapped[list[ChatSession]] = relationship(
        back_populates="trip",
    )


class TripDay(Base):
    __tablename__ = "trip_days"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    trip_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("trips.id"))
    day_index: Mapped[int] = mapped_column(Integer)
    date: Mapped[date | None] = mapped_column(Date)
    summary: Mapped[str | None] = mapped_column(Text)
    total_distance_km: Mapped[int | None] = mapped_column(Integer)
    total_duration_hours: Mapped[float | None] = mapped_column(Numeric(6, 1))
    stay_city: Mapped[str | None] = mapped_column(String(50))

    trip: Mapped[Trip] = relationship(back_populates="days")
    segments: Mapped[list[TripSegment]] = relationship(
        back_populates="trip_day",
        cascade="all, delete-orphan",
        order_by="TripSegment.segment_index",
    )


class TripSegment(Base):
    __tablename__ = "trip_segments"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    trip_day_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("trip_days.id"))
    segment_index: Mapped[int] = mapped_column(Integer)
    origin_name: Mapped[str] = mapped_column(String(100))
    origin_lat: Mapped[Decimal | None] = mapped_column(Numeric(10, 7))
    origin_lng: Mapped[Decimal | None] = mapped_column(Numeric(10, 7))
    destination_name: Mapped[str] = mapped_column(String(100))
    destination_lat: Mapped[Decimal | None] = mapped_column(Numeric(10, 7))
    destination_lng: Mapped[Decimal | None] = mapped_column(Numeric(10, 7))
    distance_km: Mapped[int | None] = mapped_column(Integer)
    duration_minutes: Mapped[int | None] = mapped_column(Integer)
    route_polyline: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)

    trip_day: Mapped[TripDay] = relationship(back_populates="segments")
    poi_recommendations: Mapped[list[POIRecommendation]] = relationship(
        back_populates="trip_segment", cascade="all, delete-orphan",
    )
    roadbook_segment_rel: Mapped[RoadbookSegment | None] = relationship(
        back_populates="trip_segment", uselist=False,
    )


class POIRecommendation(Base):
    __tablename__ = "poi_recommendations"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    trip_segment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("trip_segments.id"))
    name: Mapped[str] = mapped_column(String(100))
    type: Mapped[POIType] = mapped_column(Enum(POIType, values_callable=lambda x: [e.value for e in x]))
    lat: Mapped[Decimal | None] = mapped_column(Numeric(10, 7))
    lng: Mapped[Decimal | None] = mapped_column(Numeric(10, 7))
    rating: Mapped[Decimal | None] = mapped_column(Numeric(2, 1))
    description: Mapped[str | None] = mapped_column(Text)
    detour_distance_km: Mapped[int | None] = mapped_column(Integer)

    trip_segment: Mapped[TripSegment] = relationship(back_populates="poi_recommendations")
    evidence_items: Mapped[list[POIEvidence]] = relationship(
        back_populates="poi_recommendation", cascade="all, delete-orphan",
    )


# ────────────────────────────────────────────
# 路书
# ────────────────────────────────────────────

class Roadbook(Base):
    __tablename__ = "roadbooks"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    trip_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("trips.id"), unique=True)
    style: Mapped[RoadbookStyle] = mapped_column(Enum(RoadbookStyle, values_callable=lambda x: [e.value for e in x]))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )

    trip: Mapped[Trip] = relationship(back_populates="roadbook_rel")
    segments: Mapped[list[RoadbookSegment]] = relationship(
        back_populates="roadbook", cascade="all, delete-orphan",
    )


class RoadbookSegment(Base):
    __tablename__ = "roadbook_segments"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    roadbook_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("roadbooks.id"))
    trip_segment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("trip_segments.id"))
    title: Mapped[str] = mapped_column(String(100))
    content: Mapped[str | None] = mapped_column(Text)
    tips: Mapped[str | None] = mapped_column(Text)

    roadbook: Mapped[Roadbook] = relationship(back_populates="segments")
    trip_segment: Mapped[TripSegment] = relationship(back_populates="roadbook_segment_rel")


# ────────────────────────────────────────────
# 对话
# ────────────────────────────────────────────

class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    trip_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("trips.id"), nullable=True)
    title: Mapped[str | None] = mapped_column(String(100))
    agent_type: Mapped[AgentType] = mapped_column(Enum(AgentType, values_callable=lambda x: [e.value for e in x]))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )

    user: Mapped[User] = relationship(back_populates="chat_sessions")
    trip: Mapped[Trip | None] = relationship(back_populates="chat_sessions")
    messages: Mapped[list[ChatMessage]] = relationship(
        back_populates="session", cascade="all, delete-orphan",
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("chat_sessions.id"))
    role: Mapped[ChatRole] = mapped_column(Enum(ChatRole, values_callable=lambda x: [e.value for e in x]))
    content: Mapped[str] = mapped_column(Text)
    tool_calls: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )

    session: Mapped[ChatSession] = relationship(back_populates="messages")


class AgentRun(Base):
    """一次可回放的 Agent Harness 执行。"""

    __tablename__ = "agent_runs"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("chat_sessions.id", ondelete="CASCADE"), index=True,
    )
    agent_type: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(30), default="running", index=True)
    model_id: Mapped[str] = mapped_column(String(100))
    max_steps: Mapped[int] = mapped_column(Integer)
    timeout_seconds: Mapped[float] = mapped_column(Numeric(8, 2))
    step_count: Mapped[int] = mapped_column(Integer, default=0)
    error_code: Mapped[str | None] = mapped_column(String(100))
    prompt_version: Mapped[str] = mapped_column(String(50), default="1")
    tool_versions: Mapped[dict | None] = mapped_column(JSONB)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AgentStep(Base):
    """Agent Run 中的一次模型决策步骤。"""

    __tablename__ = "agent_steps"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    run_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("agent_runs.id", ondelete="CASCADE"), index=True,
    )
    step_index: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(30), default="running")
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        UniqueConstraint("run_id", "step_index", name="uq_agent_steps_run_step"),
    )


class AgentToolCall(Base):
    """结构化工具调用记录，不保存凭据。"""

    __tablename__ = "agent_tool_calls"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    run_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("agent_runs.id", ondelete="CASCADE"), index=True,
    )
    step_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("agent_steps.id", ondelete="SET NULL"),
    )
    call_id: Mapped[str] = mapped_column(String(200))
    tool_name: Mapped[str] = mapped_column(String(100), index=True)
    tool_version: Mapped[str] = mapped_column(String(50), default="1")
    risk_level: Mapped[str] = mapped_column(String(50), default="READ_ONLY")
    status: Mapped[str] = mapped_column(String(30), default="running")
    input_data: Mapped[dict | None] = mapped_column(JSONB)
    output_text: Mapped[str | None] = mapped_column(Text)
    result_code: Mapped[str | None] = mapped_column(String(100))
    retryable: Mapped[bool] = mapped_column(Boolean, default=False)
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        UniqueConstraint("run_id", "call_id", name="uq_agent_tool_calls_run_call"),
    )


class TripDraft(Base):
    """Agent 生成、用户确认前不可进入正式行程的数据。"""

    __tablename__ = "trip_drafts"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("chat_sessions.id", ondelete="CASCADE"), index=True,
    )
    status: Mapped[str] = mapped_column(String(30), default="pending", index=True)
    trip_input: Mapped[dict] = mapped_column(JSONB)
    plan_data: Mapped[dict] = mapped_column(JSONB)
    validation: Mapped[dict] = mapped_column(JSONB)
    confirmed_trip_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("trips.id", ondelete="SET NULL"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(),
    )
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


# ────────────────────────────────────────────
# 推荐路线（精选内容）
# ────────────────────────────────────────────

class RecommendedRoute(Base):
    __tablename__ = "recommended_routes"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(100))
    subtitle: Mapped[str | None] = mapped_column(String(200))
    origin_name: Mapped[str] = mapped_column(String(100))
    destination_name: Mapped[str] = mapped_column(String(100))
    origin_lat: Mapped[Decimal | None] = mapped_column(Numeric(10, 7))
    origin_lng: Mapped[Decimal | None] = mapped_column(Numeric(10, 7))
    destination_lat: Mapped[Decimal | None] = mapped_column(Numeric(10, 7))
    destination_lng: Mapped[Decimal | None] = mapped_column(Numeric(10, 7))
    total_distance_km: Mapped[int | None] = mapped_column(Integer)
    total_days: Mapped[int | None] = mapped_column(Integer)
    cover_image: Mapped[str | None] = mapped_column(String(500))
    highlights: Mapped[dict | None] = mapped_column(JSONB)  # ["黄山", "千岛湖"]
    tags: Mapped[dict | None] = mapped_column(JSONB)  # ["山水", "人文"]
    description: Mapped[str | None] = mapped_column(Text)
    polyline: Mapped[str | None] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )

    evidence_items: Mapped[list[RouteEvidence]] = relationship(
        back_populates="route", cascade="all, delete-orphan",
    )
    quality: Mapped[RouteQuality | None] = relationship(
        back_populates="route", uselist=False, cascade="all, delete-orphan",
    )
    content_links: Mapped[list[RouteContentLink]] = relationship(
        back_populates="recommended_route", cascade="all, delete-orphan",
    )
    evidence_scores: Mapped[list[RouteEvidenceScore]] = relationship(
        back_populates="recommended_route", cascade="all, delete-orphan",
    )


# ────────────────────────────────────────────
# 内容来源 & 证据
# ────────────────────────────────────────────

class RouteEvidence(Base):
    __tablename__ = "route_evidence"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    recommended_route_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("recommended_routes.id"),
    )
    title: Mapped[str] = mapped_column(String(200))
    summary: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str | None] = mapped_column(String(500))
    source_name: Mapped[str | None] = mapped_column(String(100))
    evidence_type: Mapped[EvidenceType] = mapped_column(
        Enum(EvidenceType, values_callable=lambda x: [e.value for e in x]),
        default=EvidenceType.REVIEW,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )

    route: Mapped[RecommendedRoute] = relationship(back_populates="evidence_items")


class POIEvidence(Base):
    __tablename__ = "poi_evidence"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    poi_recommendation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("poi_recommendations.id"),
    )
    title: Mapped[str] = mapped_column(String(200))
    summary: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str | None] = mapped_column(String(500))
    source_name: Mapped[str | None] = mapped_column(String(100))
    evidence_type: Mapped[EvidenceType] = mapped_column(
        Enum(EvidenceType, values_callable=lambda x: [e.value for e in x]),
        default=EvidenceType.REVIEW,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )

    poi_recommendation: Mapped[POIRecommendation] = relationship(
        back_populates="evidence_items",
    )


class RouteQuality(Base):
    __tablename__ = "route_quality"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    recommended_route_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("recommended_routes.id"), unique=True,
    )
    overall_score: Mapped[Decimal | None] = mapped_column(Numeric(3, 1))
    scenery_score: Mapped[Decimal | None] = mapped_column(Numeric(3, 1))
    road_condition_score: Mapped[Decimal | None] = mapped_column(Numeric(3, 1))
    safety_score: Mapped[Decimal | None] = mapped_column(Numeric(3, 1))
    review_count: Mapped[int] = mapped_column(Integer, default=0)
    summary: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(),
    )

    route: Mapped[RecommendedRoute] = relationship(back_populates="quality")


# ────────────────────────────────────────────
# 内容来源 & 证据
# ────────────────────────────────────────────

class ContentSource(Base):
    __tablename__ = "content_sources"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    url: Mapped[str] = mapped_column(String(2000))
    title: Mapped[str] = mapped_column(String(300))
    source_type: Mapped[ContentSourceType] = mapped_column(
        Enum(ContentSourceType, values_callable=lambda x: [e.value for e in x]),
    )
    status: Mapped[ContentSourceStatus] = mapped_column(
        Enum(ContentSourceStatus, values_callable=lambda x: [e.value for e in x]),
        default=ContentSourceStatus.ACTIVE,
    )
    freshness: Mapped[ContentFreshness] = mapped_column(
        Enum(ContentFreshness, values_callable=lambda x: [e.value for e in x]),
        default=ContentFreshness.FRESH,
    )
    author: Mapped[str | None] = mapped_column(String(100))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    fetched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    summary: Mapped[str | None] = mapped_column(Text)
    language: Mapped[str | None] = mapped_column(String(10))
    extra_metadata: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(),
    )

    article: Mapped[TravelArticle | None] = relationship(
        back_populates="content_source", uselist=False, cascade="all, delete-orphan",
    )
    video: Mapped[TravelVideo | None] = relationship(
        back_populates="content_source", uselist=False, cascade="all, delete-orphan",
    )
    poi_content_links: Mapped[list[POIContentLink]] = relationship(
        back_populates="content_source", cascade="all, delete-orphan",
    )
    route_content_links: Mapped[list[RouteContentLink]] = relationship(
        back_populates="content_source", cascade="all, delete-orphan",
    )


class TravelArticle(Base):
    __tablename__ = "travel_articles"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    content_source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("content_sources.id"), unique=True,
    )
    body_text: Mapped[str | None] = mapped_column(Text)
    word_count: Mapped[int | None] = mapped_column(Integer)
    cover_image_url: Mapped[str | None] = mapped_column(String(500))
    key_points: Mapped[dict | None] = mapped_column(JSONB)

    content_source: Mapped[ContentSource] = relationship(back_populates="article")


class TravelVideo(Base):
    __tablename__ = "travel_videos"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    content_source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("content_sources.id"), unique=True,
    )
    platform: Mapped[str | None] = mapped_column(String(50))
    video_id: Mapped[str | None] = mapped_column(String(200))
    duration_seconds: Mapped[int | None] = mapped_column(Integer)
    thumbnail_url: Mapped[str | None] = mapped_column(String(500))
    extraction_status: Mapped[VideoExtractionStatus] = mapped_column(
        Enum(VideoExtractionStatus, values_callable=lambda x: [e.value for e in x]),
        default=VideoExtractionStatus.PENDING,
    )
    transcript: Mapped[str | None] = mapped_column(Text)
    key_frames: Mapped[dict | None] = mapped_column(JSONB)

    content_source: Mapped[ContentSource] = relationship(back_populates="video")


class ContentVersion(Base):
    """来源内容的不可变快照，用哈希避免重复版本。"""

    __tablename__ = "content_versions"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    content_source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("content_sources.id", ondelete="CASCADE"), index=True,
    )
    version_no: Mapped[int] = mapped_column(Integer)
    content_hash: Mapped[str] = mapped_column(String(64))
    raw_content: Mapped[str | None] = mapped_column(Text)
    cleaned_content: Mapped[str | None] = mapped_column(Text)
    capture_method: Mapped[str] = mapped_column(String(50), default="search_summary")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )

    __table_args__ = (
        UniqueConstraint("content_source_id", "content_hash", name="uq_content_versions_source_hash"),
        UniqueConstraint("content_source_id", "version_no", name="uq_content_versions_source_version"),
    )


class ContentFact(Base):
    """从内容版本提取、可独立审核和过期的原子事实。"""

    __tablename__ = "content_facts"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    content_source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("content_sources.id", ondelete="CASCADE"), index=True,
    )
    content_version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("content_versions.id", ondelete="CASCADE"), index=True,
    )
    subject_type: Mapped[str] = mapped_column(String(50))
    subject_name: Mapped[str] = mapped_column(String(200))
    predicate: Mapped[str] = mapped_column(String(100), index=True)
    value: Mapped[dict] = mapped_column(JSONB)
    confidence: Mapped[Decimal] = mapped_column(Numeric(4, 3))
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    valid_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    extractor: Mapped[str] = mapped_column(String(100))
    prompt_version: Mapped[str] = mapped_column(String(50))
    review_status: Mapped[str] = mapped_column(String(30), default="pending", index=True)
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    review_note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )


class FactEvidenceLink(Base):
    """事实到原文片段或视频时间点的可追溯关联。"""

    __tablename__ = "fact_evidence_links"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    fact_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("content_facts.id", ondelete="CASCADE"), index=True,
    )
    content_source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("content_sources.id", ondelete="CASCADE"),
    )
    content_version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("content_versions.id", ondelete="CASCADE"),
    )
    snippet: Mapped[str | None] = mapped_column(Text)
    video_timestamp_seconds: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )


class POIContentLink(Base):
    """POI 与内容来源的关联。poi_name + 可选坐标作为 POI 占位，不依赖 FK。"""
    __tablename__ = "poi_content_links"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    content_source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("content_sources.id"),
    )
    poi_name: Mapped[str] = mapped_column(String(200))
    poi_lat: Mapped[Decimal | None] = mapped_column(Numeric(10, 7))
    poi_lng: Mapped[Decimal | None] = mapped_column(Numeric(10, 7))
    relation: Mapped[ContentRelation] = mapped_column(
        Enum(ContentRelation, values_callable=lambda x: [e.value for e in x]),
        default=ContentRelation.PRIMARY,
    )
    relevance_score: Mapped[Decimal | None] = mapped_column(Numeric(3, 2))
    context_snippet: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )

    content_source: Mapped[ContentSource] = relationship(
        back_populates="poi_content_links",
    )


class RouteContentLink(Base):
    """推荐路线与内容来源的关联。"""
    __tablename__ = "route_content_links"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    content_source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("content_sources.id"),
    )
    recommended_route_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("recommended_routes.id"),
    )
    relation: Mapped[ContentRelation] = mapped_column(
        Enum(ContentRelation, values_callable=lambda x: [e.value for e in x]),
        default=ContentRelation.PRIMARY,
    )
    relevance_score: Mapped[Decimal | None] = mapped_column(Numeric(3, 2))
    context_snippet: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )

    content_source: Mapped[ContentSource] = relationship(
        back_populates="route_content_links",
    )
    recommended_route: Mapped[RecommendedRoute] = relationship(
        back_populates="content_links",
    )


class RouteEvidenceScore(Base):
    """推荐路线的证据评分。"""
    __tablename__ = "route_evidence_scores"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    recommended_route_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("recommended_routes.id"),
    )
    source_diversity: Mapped[Decimal | None] = mapped_column(Numeric(3, 2))
    content_freshness: Mapped[Decimal | None] = mapped_column(Numeric(3, 2))
    coverage_score: Mapped[Decimal | None] = mapped_column(Numeric(3, 2))
    overall_score: Mapped[Decimal | None] = mapped_column(Numeric(3, 2))
    scoring_metadata: Mapped[dict | None] = mapped_column(JSONB)
    scored_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )

    recommended_route: Mapped[RecommendedRoute] = relationship(
        back_populates="evidence_scores",
    )


# ────────────────────────────────────────────
# 采集任务
# ────────────────────────────────────────────

class CollectionTask(Base):
    """采集任务记录，用于本地/手动研究工作流。"""
    __tablename__ = "collection_tasks"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True,
    )
    name: Mapped[str] = mapped_column(String(200))
    task_type: Mapped[CollectionTaskType] = mapped_column(
        Enum(CollectionTaskType, values_callable=lambda x: [e.value for e in x]),
        default=CollectionTaskType.MANUAL,
    )
    status: Mapped[CollectionTaskStatus] = mapped_column(
        Enum(CollectionTaskStatus, values_callable=lambda x: [e.value for e in x]),
        default=CollectionTaskStatus.PENDING,
    )
    stage: Mapped[str] = mapped_column(String(50), default="planning")
    progress: Mapped[int] = mapped_column(Integer, default=0)
    target_platform: Mapped[str | None] = mapped_column(String(50))
    config: Mapped[dict | None] = mapped_column(JSONB)
    idempotency_key: Mapped[str | None] = mapped_column(String(200))
    request_hash: Mapped[str | None] = mapped_column(String(64))
    lease_owner: Mapped[str | None] = mapped_column(String(100))
    lease_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    heartbeat_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancel_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    parent_task_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("collection_tasks.id", ondelete="SET NULL"),
    )
    retry_mode: Mapped[str | None] = mapped_column(String(30))
    total_count: Mapped[int] = mapped_column(Integer, default=0)
    success_count: Mapped[int] = mapped_column(Integer, default=0)
    failed_count: Mapped[int] = mapped_column(Integer, default=0)
    skipped_count: Mapped[int] = mapped_column(Integer, default=0)
    degraded_count: Mapped[int] = mapped_column(Integer, default=0)
    result_summary: Mapped[str | None] = mapped_column(Text)
    error_message: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(),
    )

    __table_args__ = (
        CheckConstraint("progress >= 0 AND progress <= 100", name="ck_collection_tasks_progress"),
        UniqueConstraint("owner_id", "idempotency_key", name="uq_collection_tasks_owner_idempotency"),
    )


class CollectionTaskItem(Base):
    """采集任务中的单个 URL，保存可重试的细粒度执行状态。"""

    __tablename__ = "collection_task_items"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    task_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("collection_tasks.id", ondelete="CASCADE"), index=True,
    )
    source_url: Mapped[str] = mapped_column(String(2000))
    normalized_url: Mapped[str] = mapped_column(String(2000))
    platform: Mapped[str | None] = mapped_column(String(50))
    stage: Mapped[str] = mapped_column(String(50), default="planning")
    status: Mapped[str] = mapped_column(String(30), default="pending")
    attempt_count: Mapped[int] = mapped_column(Integer, default=0)
    last_error: Mapped[str | None] = mapped_column(Text)
    content_source_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("content_sources.id", ondelete="SET NULL"),
    )
    result_metadata: Mapped[dict | None] = mapped_column(JSONB)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(),
    )

    __table_args__ = (
        UniqueConstraint("task_id", "normalized_url", name="uq_collection_task_items_url"),
    )


class CollectionTaskEvent(Base):
    """任务事件日志；自增 ID 同时作为 SSE 的持久化游标。"""

    __tablename__ = "collection_task_events"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    task_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("collection_tasks.id", ondelete="CASCADE"), index=True,
    )
    event_type: Mapped[str] = mapped_column(String(50))
    stage: Mapped[str | None] = mapped_column(String(50))
    payload: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True,
    )
