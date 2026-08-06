from __future__ import annotations

import uuid
import inspect
from types import SimpleNamespace

from fastapi.testclient import TestClient

import api.v1.collection as collection_api
from app.dependencies import get_current_user, get_db
from app.main import app
from models.enums import CollectionTaskStatus, CollectionTaskType
from models.schemas import CollectionTaskOut
from services.collection_task_service import IdempotencyConflictError
from services.search_discovery_service import SearchDiscoveryService


def _task_out(owner_id: uuid.UUID) -> CollectionTaskOut:
    return CollectionTaskOut(
        id=uuid.uuid4(),
        owner_id=owner_id,
        name="川西公开内容采集",
        task_type=CollectionTaskType.SEARXNG_SEARCH,
        status=CollectionTaskStatus.PENDING,
    )


def _client(user_id: uuid.UUID) -> TestClient:
    async def fake_user():
        return SimpleNamespace(id=user_id)

    async def fake_db():
        yield object()

    app.dependency_overrides[get_current_user] = fake_user
    app.dependency_overrides[get_db] = fake_db
    return TestClient(app)


def test_create_task_returns_202_and_binds_owner_and_idempotency(monkeypatch) -> None:
    user_id = uuid.uuid4()
    captured: dict = {}

    async def fake_create_task(**kwargs):
        captured.update(kwargs)
        return _task_out(user_id)

    monkeypatch.setattr(collection_api, "create_task", fake_create_task)
    try:
        with _client(user_id) as client:
            response = client.post(
                "/api/v1/collection/tasks",
                headers={"Idempotency-Key": "golden-route-001"},
                json={
                    "name": "川西公开内容采集",
                    "task_type": "searxng_search",
                    "config": {"query": "川西五日自驾"},
                },
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 202
    assert captured["owner_id"] == user_id
    assert captured["idempotency_key"] == "golden-route-001"
    assert len(captured["request_hash"]) == 64


def test_reusing_idempotency_key_for_different_request_returns_409(monkeypatch) -> None:
    user_id = uuid.uuid4()

    async def fake_create_task(**kwargs):
        raise IdempotencyConflictError("幂等键已用于不同的采集请求")

    monkeypatch.setattr(collection_api, "create_task", fake_create_task)
    try:
        with _client(user_id) as client:
            response = client.post(
                "/api/v1/collection/tasks",
                headers={"Idempotency-Key": "duplicate-key"},
                json={"name": "不同请求"},
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 409


def test_client_cannot_patch_task_state() -> None:
    with TestClient(app) as client:
        response = client.patch(
            f"/api/v1/collection/tasks/{uuid.uuid4()}",
            json={"status": "completed"},
        )

    assert response.status_code == 405


def test_discover_task_contract_accepts_owner_id() -> None:
    parameters = inspect.signature(SearchDiscoveryService.discover_as_task).parameters

    assert "owner_id" in parameters


def test_collection_task_response_contains_runtime_progress_fields() -> None:
    task = _task_out(uuid.uuid4())
    payload = task.model_dump(mode="json")

    assert payload["stage"] == "planning"
    assert payload["progress"] == 0
    assert payload["total_count"] == 0
    assert payload["error_message"] is None
    assert "retry_mode" in payload


def test_discover_endpoint_enqueues_and_returns_202(monkeypatch) -> None:
    user_id = uuid.uuid4()
    captured: dict = {}

    async def fake_create_task(**kwargs):
        captured.update(kwargs)
        return _task_out(user_id)

    monkeypatch.setattr(collection_api, "create_task", fake_create_task)
    try:
        with _client(user_id) as client:
            response = client.post(
                "/api/v1/collection/discover",
                params={"query": "川西五日自驾", "max_results": 5},
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 202
    assert response.json()["status"] == "pending"
    assert captured["owner_id"] == user_id
    assert captured["config"]["query"] == "川西五日自驾"
    assert captured["config"]["max_results_per_platform"] == 5
