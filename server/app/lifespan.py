"""FastAPI application lifecycle."""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI

from db.session import async_engine
from app.config import settings
from workflows.collection_worker import CollectionWorker


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Record process start time and release shared database resources."""
    app.state.started_at = datetime.now(timezone.utc)
    collection_worker: CollectionWorker | None = None
    if settings.COLLECTION_WORKER_ENABLED:
        collection_worker = CollectionWorker()
        collection_worker.start()
    app.state.collection_worker = collection_worker
    try:
        yield
    finally:
        if collection_worker is not None:
            await collection_worker.stop()
        await async_engine.dispose()
