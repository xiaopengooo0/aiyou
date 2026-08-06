"""add content and evidence tables

Revision ID: 20260520_0001
Revises:
Create Date: 2026-05-20 21:00:00
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = "20260520_0001"
down_revision = "20260514_0000"
branch_labels = None
depends_on = None


def _create_enum_if_not_exists(name: str, values: str) -> None:
    op.execute(f"""
        DO $$ BEGIN
            CREATE TYPE {name} AS ENUM ({values});
        EXCEPTION WHEN duplicate_object THEN NULL;
        END $$;
    """)


_ENUM_TYPES = postgresql.ENUM(
    "review", "guide", "official",
    name="evidencetype", create_type=False,
)
_ENUM_CS_TYPE = postgresql.ENUM(
    "official", "article", "video", "blog", "social", "mixed", "search_result",
    name="contentsourcetype", create_type=False,
)
_ENUM_CS_STATUS = postgresql.ENUM(
    "active", "archived", "broken",
    name="contentsourcestatus", create_type=False,
)
_ENUM_FRESHNESS = postgresql.ENUM(
    "fresh", "stale", "outdated",
    name="contentfreshness", create_type=False,
)
_ENUM_RELATION = postgresql.ENUM(
    "primary", "supplementary", "inspiration", "warning",
    name="contentrelation", create_type=False,
)
_ENUM_VIDEO_STATUS = postgresql.ENUM(
    "pending", "processing", "completed", "failed",
    name="videoextractionstatus", create_type=False,
)


def upgrade() -> None:
    _create_enum_if_not_exists("evidencetype", "'review', 'guide', 'official'")
    _create_enum_if_not_exists("contentsourcetype", "'official', 'article', 'video', 'blog', 'social', 'mixed', 'search_result'")
    _create_enum_if_not_exists("contentsourcestatus", "'active', 'archived', 'broken'")
    _create_enum_if_not_exists("contentfreshness", "'fresh', 'stale', 'outdated'")
    _create_enum_if_not_exists("contentrelation", "'primary', 'supplementary', 'inspiration', 'warning'")
    _create_enum_if_not_exists("videoextractionstatus", "'pending', 'processing', 'completed', 'failed'")

    op.create_table(
        "route_evidence",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("recommended_route_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("source_url", sa.String(length=500), nullable=True),
        sa.Column("source_name", sa.String(length=100), nullable=True),
        sa.Column("evidence_type", _ENUM_TYPES, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["recommended_route_id"], ["recommended_routes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_route_evidence_route_id", "route_evidence", ["recommended_route_id"])

    op.create_table(
        "poi_evidence",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("poi_recommendation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("source_url", sa.String(length=500), nullable=True),
        sa.Column("source_name", sa.String(length=100), nullable=True),
        sa.Column("evidence_type", _ENUM_TYPES, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["poi_recommendation_id"], ["poi_recommendations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_poi_evidence_poi_id", "poi_evidence", ["poi_recommendation_id"])

    op.create_table(
        "route_quality",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("recommended_route_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("overall_score", sa.Numeric(3, 1), nullable=True),
        sa.Column("scenery_score", sa.Numeric(3, 1), nullable=True),
        sa.Column("road_condition_score", sa.Numeric(3, 1), nullable=True),
        sa.Column("safety_score", sa.Numeric(3, 1), nullable=True),
        sa.Column("review_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["recommended_route_id"], ["recommended_routes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("recommended_route_id"),
    )
    op.create_index("idx_route_quality_route_id", "route_quality", ["recommended_route_id"])

    op.create_table(
        "content_sources",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("url", sa.String(length=2000), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("source_type", _ENUM_CS_TYPE, nullable=False),
        sa.Column("status", _ENUM_CS_STATUS, server_default="active", nullable=False),
        sa.Column("freshness", _ENUM_FRESHNESS, server_default="fresh", nullable=False),
        sa.Column("author", sa.String(length=100), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("language", sa.String(length=10), nullable=True),
        sa.Column("extra_metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_content_sources_type_status", "content_sources", ["source_type", "status"])

    op.create_table(
        "travel_articles",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("content_source_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("body_text", sa.Text(), nullable=True),
        sa.Column("word_count", sa.Integer(), nullable=True),
        sa.Column("cover_image_url", sa.String(length=500), nullable=True),
        sa.Column("key_points", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.ForeignKeyConstraint(["content_source_id"], ["content_sources.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("content_source_id"),
    )

    op.create_table(
        "travel_videos",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("content_source_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("platform", sa.String(length=50), nullable=True),
        sa.Column("video_id", sa.String(length=200), nullable=True),
        sa.Column("duration_seconds", sa.Integer(), nullable=True),
        sa.Column("thumbnail_url", sa.String(length=500), nullable=True),
        sa.Column("extraction_status", _ENUM_VIDEO_STATUS, server_default="pending", nullable=False),
        sa.Column("transcript", sa.Text(), nullable=True),
        sa.Column("key_frames", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.ForeignKeyConstraint(["content_source_id"], ["content_sources.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("content_source_id"),
    )

    op.create_table(
        "poi_content_links",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("content_source_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("poi_name", sa.String(length=200), nullable=False),
        sa.Column("poi_lat", sa.Numeric(10, 7), nullable=True),
        sa.Column("poi_lng", sa.Numeric(10, 7), nullable=True),
        sa.Column("relation", _ENUM_RELATION, server_default="primary", nullable=False),
        sa.Column("relevance_score", sa.Numeric(3, 2), nullable=True),
        sa.Column("context_snippet", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["content_source_id"], ["content_sources.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_poi_content_links_poi_name", "poi_content_links", ["poi_name"])
    op.create_index("idx_poi_content_links_source_id", "poi_content_links", ["content_source_id"])

    op.create_table(
        "route_content_links",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("content_source_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("recommended_route_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("relation", _ENUM_RELATION, server_default="primary", nullable=False),
        sa.Column("relevance_score", sa.Numeric(3, 2), nullable=True),
        sa.Column("context_snippet", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["content_source_id"], ["content_sources.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["recommended_route_id"], ["recommended_routes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_route_content_links_route_id", "route_content_links", ["recommended_route_id"])
    op.create_index("idx_route_content_links_source_id", "route_content_links", ["content_source_id"])

    op.create_table(
        "route_evidence_scores",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("recommended_route_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_diversity", sa.Numeric(3, 2), nullable=True),
        sa.Column("content_freshness", sa.Numeric(3, 2), nullable=True),
        sa.Column("coverage_score", sa.Numeric(3, 2), nullable=True),
        sa.Column("overall_score", sa.Numeric(3, 2), nullable=True),
        sa.Column("scoring_metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("scored_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["recommended_route_id"], ["recommended_routes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_route_evidence_scores_route_id", "route_evidence_scores", ["recommended_route_id"])


def downgrade() -> None:
    op.drop_index("idx_route_evidence_scores_route_id", table_name="route_evidence_scores")
    op.drop_table("route_evidence_scores")

    op.drop_index("idx_route_content_links_source_id", table_name="route_content_links")
    op.drop_index("idx_route_content_links_route_id", table_name="route_content_links")
    op.drop_table("route_content_links")

    op.drop_index("idx_poi_content_links_source_id", table_name="poi_content_links")
    op.drop_index("idx_poi_content_links_poi_name", table_name="poi_content_links")
    op.drop_table("poi_content_links")

    op.drop_table("travel_videos")
    op.drop_table("travel_articles")

    op.drop_index("idx_content_sources_type_status", table_name="content_sources")
    op.drop_table("content_sources")

    op.drop_index("idx_route_quality_route_id", table_name="route_quality")
    op.drop_table("route_quality")

    op.drop_index("idx_poi_evidence_poi_id", table_name="poi_evidence")
    op.drop_table("poi_evidence")

    op.drop_index("idx_route_evidence_route_id", table_name="route_evidence")
    op.drop_table("route_evidence")

    bind = op.get_bind()
    _ENUM_VIDEO_STATUS.drop(bind, checkfirst=True)
    _ENUM_TYPES.drop(bind, checkfirst=True)
    _ENUM_RELATION.drop(bind, checkfirst=True)
    _ENUM_FRESHNESS.drop(bind, checkfirst=True)
    _ENUM_CS_STATUS.drop(bind, checkfirst=True)
    _ENUM_CS_TYPE.drop(bind, checkfirst=True)
