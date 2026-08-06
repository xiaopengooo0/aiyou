"""align enum values with current application models

Revision ID: 20260805_0001
Revises: 20260521_0001
Create Date: 2026-08-05 16:30:00
"""

from __future__ import annotations

from alembic import op


revision = "20260805_0001"
down_revision = "20260521_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TYPE contentsourcetype ADD VALUE IF NOT EXISTS 'search_result'")
    op.execute("ALTER TYPE collectiontasktype ADD VALUE IF NOT EXISTS 'searxng_search'")
    op.execute("ALTER TYPE collectiontasktype ADD VALUE IF NOT EXISTS 'mcp_crawl'")


def downgrade() -> None:
    # PostgreSQL enum values cannot be removed safely in-place. The downgrade
    # intentionally preserves the additive values while keeping schema/data valid.
    pass
