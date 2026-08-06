from __future__ import annotations

from types import SimpleNamespace
import uuid

from fastapi.testclient import TestClient

import api.v1.content as content_api
from app.dependencies import get_current_user, get_db
from app.main import app


def test_content_source_management_filters_are_forwarded(monkeypatch) -> None:
    captured: dict = {}

    async def fake_user():
        return SimpleNamespace(id=uuid.uuid4())

    async def fake_db():
        yield object()

    async def fake_list_content_sources(db, **kwargs):
        captured.update(kwargs)
        return []

    app.dependency_overrides[get_current_user] = fake_user
    app.dependency_overrides[get_db] = fake_db
    monkeypatch.setattr(content_api, "list_content_sources", fake_list_content_sources)
    try:
        with TestClient(app) as client:
            response = client.get(
                "/api/v1/content/sources",
                params={
                    "include_inactive": "true",
                    "status": "archived",
                    "source_type": "article",
                    "query": "平潭",
                    "limit": 50,
                },
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert captured["include_inactive"] is True
    assert captured["source_status"].value == "archived"
    assert captured["source_type"].value == "article"
    assert captured["query"] == "平潭"
    assert captured["limit"] == 50
