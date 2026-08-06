"""add content versions and reviewable facts

Revision ID: 20260806_0002
Revises: 20260806_0001
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20260806_0002"
down_revision = "20260806_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "content_versions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("content_source_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("content_sources.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version_no", sa.Integer(), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("raw_content", sa.Text()),
        sa.Column("cleaned_content", sa.Text()),
        sa.Column("capture_method", sa.String(50), nullable=False, server_default="search_summary"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("content_source_id", "content_hash", name="uq_content_versions_source_hash"),
        sa.UniqueConstraint("content_source_id", "version_no", name="uq_content_versions_source_version"),
    )
    op.create_index("ix_content_versions_content_source_id", "content_versions", ["content_source_id"])

    op.create_table(
        "content_facts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("content_source_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("content_sources.id", ondelete="CASCADE"), nullable=False),
        sa.Column("content_version_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("content_versions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("subject_type", sa.String(50), nullable=False),
        sa.Column("subject_name", sa.String(200), nullable=False),
        sa.Column("predicate", sa.String(100), nullable=False),
        sa.Column("value", postgresql.JSONB(), nullable=False),
        sa.Column("confidence", sa.Numeric(4, 3), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("valid_until", sa.DateTime(timezone=True)),
        sa.Column("extractor", sa.String(100), nullable=False),
        sa.Column("prompt_version", sa.String(50), nullable=False),
        sa.Column("review_status", sa.String(30), nullable=False, server_default="pending"),
        sa.Column("reviewed_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id")),
        sa.Column("reviewed_at", sa.DateTime(timezone=True)),
        sa.Column("review_note", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_content_facts_content_source_id", "content_facts", ["content_source_id"])
    op.create_index("ix_content_facts_content_version_id", "content_facts", ["content_version_id"])
    op.create_index("ix_content_facts_predicate", "content_facts", ["predicate"])
    op.create_index("ix_content_facts_review_status", "content_facts", ["review_status"])

    op.create_table(
        "fact_evidence_links",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("fact_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("content_facts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("content_source_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("content_sources.id", ondelete="CASCADE"), nullable=False),
        sa.Column("content_version_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("content_versions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("snippet", sa.Text()),
        sa.Column("video_timestamp_seconds", sa.Integer()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_fact_evidence_links_fact_id", "fact_evidence_links", ["fact_id"])


def downgrade() -> None:
    op.drop_table("fact_evidence_links")
    op.drop_table("content_facts")
    op.drop_table("content_versions")
