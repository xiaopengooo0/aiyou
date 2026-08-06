"""Dependency health probes used by readiness endpoints and smoke tests."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from typing import Any

import httpx
from redis.asyncio import Redis
from sqlalchemy import text

from app.config import settings
from db.session import async_engine

Probe = Callable[[], Awaitable[None]]


async def _check_database() -> None:
    async with async_engine.connect() as connection:
        await connection.execute(text("SELECT 1"))


async def _check_redis() -> None:
    client = Redis.from_url(settings.REDIS_URL, decode_responses=True)
    try:
        if not await client.ping():
            raise RuntimeError("redis ping failed")
    finally:
        await client.aclose()


async def _check_searxng() -> None:
    timeout = httpx.Timeout(settings.HEALTHCHECK_TIMEOUT_SECONDS)
    # Internal localhost dependency: never route through workstation proxies.
    async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
        response = await client.get(f"{settings.SEARXNG_URL.rstrip('/')}/")
        response.raise_for_status()


async def _run_probe(name: str, probe: Probe) -> tuple[str, dict[str, Any]]:
    started_at = time.perf_counter()
    try:
        await asyncio.wait_for(
            probe(),
            timeout=settings.HEALTHCHECK_TIMEOUT_SECONDS,
        )
    except Exception as exc:
        return name, {
            "status": "unhealthy",
            "latency_ms": round((time.perf_counter() - started_at) * 1000, 2),
            "error": type(exc).__name__,
        }
    return name, {
        "status": "healthy",
        "latency_ms": round((time.perf_counter() - started_at) * 1000, 2),
    }


async def dependency_report() -> dict[str, Any]:
    """Return a redacted, machine-readable dependency report."""
    results = await asyncio.gather(
        _run_probe("database", _check_database),
        _run_probe("redis", _check_redis),
        _run_probe("searxng", _check_searxng),
    )
    dependencies = dict(results)
    ready = all(item["status"] == "healthy" for item in dependencies.values())
    return {
        "status": "ready" if ready else "not_ready",
        "dependencies": dependencies,
    }
