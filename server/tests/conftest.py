from __future__ import annotations

import pytest

from app.config import settings


@pytest.fixture(autouse=True)
def disable_background_workers_during_tests(monkeypatch):
    """单元/集成测试显式控制 Worker，避免误消费开发库中的任务。"""
    monkeypatch.setattr(settings, "COLLECTION_WORKER_ENABLED", False)
