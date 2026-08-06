from __future__ import annotations

import asyncio
import os
from pathlib import Path
import subprocess
import sys

import asyncpg
import pytest


SERVER_ROOT = Path(__file__).resolve().parents[2]
EXPECTED_TABLES = {
    "users",
    "vehicles",
    "user_preferences",
    "trips",
    "trip_days",
    "trip_segments",
    "poi_recommendations",
    "roadbooks",
    "roadbook_segments",
    "chat_sessions",
    "chat_messages",
    "recommended_routes",
    "route_evidence",
    "poi_evidence",
    "route_quality",
    "content_sources",
    "travel_articles",
    "travel_videos",
    "poi_content_links",
    "route_content_links",
    "route_evidence_scores",
    "collection_tasks",
    "collection_task_items",
    "collection_task_events",
    "agent_runs",
    "agent_steps",
    "agent_tool_calls",
    "trip_drafts",
    "content_versions",
    "content_facts",
    "fact_evidence_links",
}


def _database_url() -> str:
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL must point to a disposable PostgreSQL database")
    if url.rsplit("/", 1)[-1] in {"aiyou", "postgres"}:
        pytest.fail("TEST_DATABASE_URL must not point to the development or postgres database")
    return url


def _run_alembic(target: str, database_url: str) -> None:
    environment = os.environ.copy()
    environment["DATABASE_URL"] = database_url
    subprocess.run(
        [sys.executable, "-m", "alembic", "-c", "alembic.ini", *target.split()],
        cwd=SERVER_ROOT,
        env=environment,
        check=True,
    )


async def _table_names(database_url: str) -> set[str]:
    asyncpg_url = database_url.replace("postgresql+asyncpg://", "postgresql://", 1)
    connection = await asyncpg.connect(asyncpg_url)
    try:
        rows = await connection.fetch(
            """
            SELECT tablename
            FROM pg_tables
            WHERE schemaname = 'public'
              AND tablename <> 'alembic_version'
            """
        )
        return {row["tablename"] for row in rows}
    finally:
        await connection.close()


@pytest.mark.integration
def test_empty_database_upgrade_downgrade_upgrade() -> None:
    database_url = _database_url()

    _run_alembic("downgrade base", database_url)
    _run_alembic("upgrade head", database_url)
    assert EXPECTED_TABLES <= asyncio.run(_table_names(database_url))

    _run_alembic("downgrade base", database_url)
    assert asyncio.run(_table_names(database_url)) == set()

    _run_alembic("upgrade head", database_url)
    assert EXPECTED_TABLES <= asyncio.run(_table_names(database_url))
