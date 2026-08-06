"""add collection_tasks table

Revision ID: 20260521_0001
Revises: 20260520_0001
Create Date: 2026-05-21 10:00:00
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = "20260521_0001"
down_revision = "20260520_0001"
branch_labels = None
depends_on = None


def _create_enum_if_not_exists(name: str, values: str) -> None:
    op.execute(f"""
        DO $$ BEGIN
            CREATE TYPE {name} AS ENUM ({values});
        EXCEPTION WHEN duplicate_object THEN NULL;
        END $$;
    """)


_ENUM_TASK_TYPE = postgresql.ENUM(
    "manual", "url_fetch", "batch_import",
    name="collectiontasktype", create_type=False,
)
_ENUM_TASK_STATUS = postgresql.ENUM(
    "pending", "running", "completed", "failed", "cancelled",
    name="collectiontaskstatus", create_type=False,
)


def upgrade() -> None:
    _create_enum_if_not_exists("collectiontasktype", "'manual', 'url_fetch', 'batch_import', 'searxng_search', 'mcp_crawl'")
    _create_enum_if_not_exists("collectiontaskstatus", "'pending', 'running', 'completed', 'failed', 'cancelled'")

    # 为已有数据库补充新枚举值（IF NOT EXISTS 保证幂等）
    op.execute("ALTER TYPE collectiontasktype ADD VALUE IF NOT EXISTS 'searxng_search'")
    op.execute("ALTER TYPE collectiontasktype ADD VALUE IF NOT EXISTS 'mcp_crawl'")

    op.create_table(
        "collection_tasks",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("task_type", _ENUM_TASK_TYPE, server_default="manual", nullable=False),
        sa.Column("status", _ENUM_TASK_STATUS, server_default="pending", nullable=False),
        sa.Column("target_platform", sa.String(length=50), nullable=True),
        sa.Column("config", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("result_summary", sa.Text(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_collection_tasks_status", "collection_tasks", ["status"])
    op.create_index("idx_collection_tasks_type", "collection_tasks", ["task_type"])
    op.create_index("idx_collection_tasks_created_at", "collection_tasks", ["created_at"])


def downgrade() -> None:
    op.drop_index("idx_collection_tasks_created_at", table_name="collection_tasks")
    op.drop_index("idx_collection_tasks_type", table_name="collection_tasks")
    op.drop_index("idx_collection_tasks_status", table_name="collection_tasks")
    op.drop_table("collection_tasks")

    bind = op.get_bind()
    _ENUM_TASK_STATUS.drop(bind, checkfirst=True)
    _ENUM_TASK_TYPE.drop(bind, checkfirst=True)
