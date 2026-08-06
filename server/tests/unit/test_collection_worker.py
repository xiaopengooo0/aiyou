from __future__ import annotations

import asyncio

import pytest

from app.config import settings
from workflows.collection_worker import CollectionWorker


@pytest.mark.asyncio
async def test_collection_worker_starts_and_stops_without_pending_tasks(monkeypatch) -> None:
    worker = CollectionWorker(worker_id="test-worker")

    async def no_task():
        return None

    monkeypatch.setattr(worker, "_claim_next_task", no_task)
    monkeypatch.setattr(settings, "COLLECTION_WORKER_POLL_SECONDS", 0.01)

    worker.start()
    await asyncio.sleep(0.02)
    assert worker.running

    await worker.stop()
    assert not worker.running
