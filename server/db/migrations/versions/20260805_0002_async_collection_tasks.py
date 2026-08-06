"""add durable async collection task state

Revision ID: 20260805_0002
Revises: 20260805_0001
Create Date: 2026-08-05 17:00:00
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "20260805_0002"
down_revision = "20260805_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TYPE collectiontaskstatus ADD VALUE IF NOT EXISTS 'partial_success'")

    op.add_column(
        "collection_tasks",
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "collection_tasks",
        sa.Column("stage", sa.String(length=50), server_default="planning", nullable=False),
    )
    op.add_column(
        "collection_tasks",
        sa.Column("progress", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column("collection_tasks", sa.Column("idempotency_key", sa.String(length=200)))
    op.add_column("collection_tasks", sa.Column("request_hash", sa.String(length=64)))
    op.add_column("collection_tasks", sa.Column("lease_owner", sa.String(length=100)))
    op.add_column("collection_tasks", sa.Column("lease_expires_at", sa.DateTime(timezone=True)))
    op.add_column("collection_tasks", sa.Column("heartbeat_at", sa.DateTime(timezone=True)))
    op.add_column("collection_tasks", sa.Column("cancel_requested_at", sa.DateTime(timezone=True)))
    op.add_column(
        "collection_tasks",
        sa.Column("parent_task_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column("collection_tasks", sa.Column("retry_mode", sa.String(length=30)))
    for column_name in (
        "total_count",
        "success_count",
        "failed_count",
        "skipped_count",
        "degraded_count",
    ):
        op.add_column(
            "collection_tasks",
            sa.Column(column_name, sa.Integer(), server_default="0", nullable=False),
        )

    op.create_foreign_key(
        "fk_collection_tasks_owner_id_users",
        "collection_tasks",
        "users",
        ["owner_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "fk_collection_tasks_parent_task_id",
        "collection_tasks",
        "collection_tasks",
        ["parent_task_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_check_constraint(
        "ck_collection_tasks_progress",
        "collection_tasks",
        "progress >= 0 AND progress <= 100",
    )
    op.create_unique_constraint(
        "uq_collection_tasks_owner_idempotency",
        "collection_tasks",
        ["owner_id", "idempotency_key"],
    )
    op.create_index("ix_collection_tasks_owner_id", "collection_tasks", ["owner_id"])
    op.create_index(
        "ix_collection_tasks_lease",
        "collection_tasks",
        ["status", "lease_expires_at"],
    )

    op.create_table(
        "collection_task_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("task_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_url", sa.String(length=2000), nullable=False),
        sa.Column("normalized_url", sa.String(length=2000), nullable=False),
        sa.Column("platform", sa.String(length=50)),
        sa.Column("stage", sa.String(length=50), server_default="planning", nullable=False),
        sa.Column("status", sa.String(length=30), server_default="pending", nullable=False),
        sa.Column("attempt_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("last_error", sa.Text()),
        sa.Column("content_source_id", postgresql.UUID(as_uuid=True)),
        sa.Column("result_metadata", postgresql.JSONB(astext_type=sa.Text())),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["task_id"], ["collection_tasks.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["content_source_id"], ["content_sources.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("task_id", "normalized_url", name="uq_collection_task_items_url"),
    )
    op.create_index("ix_collection_task_items_task_id", "collection_task_items", ["task_id"])
    op.create_index(
        "ix_collection_task_items_task_status",
        "collection_task_items",
        ["task_id", "status"],
    )

    op.create_table(
        "collection_task_events",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("task_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("event_type", sa.String(length=50), nullable=False),
        sa.Column("stage", sa.String(length=50)),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text())),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["task_id"], ["collection_tasks.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_collection_task_events_task_id", "collection_task_events", ["task_id"])
    op.create_index(
        "ix_collection_task_events_task_cursor",
        "collection_task_events",
        ["task_id", "id"],
    )
    op.create_index("ix_collection_task_events_created_at", "collection_task_events", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_collection_task_events_created_at", table_name="collection_task_events")
    op.drop_index("ix_collection_task_events_task_cursor", table_name="collection_task_events")
    op.drop_index("ix_collection_task_events_task_id", table_name="collection_task_events")
    op.drop_table("collection_task_events")

    op.drop_index("ix_collection_task_items_task_status", table_name="collection_task_items")
    op.drop_index("ix_collection_task_items_task_id", table_name="collection_task_items")
    op.drop_table("collection_task_items")

    op.drop_index("ix_collection_tasks_lease", table_name="collection_tasks")
    op.drop_index("ix_collection_tasks_owner_id", table_name="collection_tasks")
    op.drop_constraint("uq_collection_tasks_owner_idempotency", "collection_tasks", type_="unique")
    op.drop_constraint("ck_collection_tasks_progress", "collection_tasks", type_="check")
    op.drop_constraint("fk_collection_tasks_parent_task_id", "collection_tasks", type_="foreignkey")
    op.drop_constraint("fk_collection_tasks_owner_id_users", "collection_tasks", type_="foreignkey")
    for column_name in (
        "degraded_count",
        "skipped_count",
        "failed_count",
        "success_count",
        "total_count",
        "retry_mode",
        "parent_task_id",
        "cancel_requested_at",
        "heartbeat_at",
        "lease_expires_at",
        "lease_owner",
        "request_hash",
        "idempotency_key",
        "progress",
        "stage",
        "owner_id",
    ):
        op.drop_column("collection_tasks", column_name)

    # PostgreSQL enum values are additive; keep partial_success on downgrade.
