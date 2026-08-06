from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient

import api.health as health_api
from app.main import app


def test_liveness_is_dependency_free() -> None:
    with TestClient(app) as client:
        response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_legacy_health_alias_is_preserved() -> None:
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_returns_200_when_all_dependencies_are_healthy(monkeypatch) -> None:
    async def fake_report() -> dict[str, Any]:
        return {
            "status": "ready",
            "dependencies": {
                "database": {"status": "healthy", "latency_ms": 1.0},
                "redis": {"status": "healthy", "latency_ms": 1.0},
                "searxng": {"status": "healthy", "latency_ms": 1.0},
            },
        }

    monkeypatch.setattr(health_api, "dependency_report", fake_report)
    with TestClient(app) as client:
        response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_readiness_returns_503_without_leaking_connection_details(monkeypatch) -> None:
    async def fake_report() -> dict[str, Any]:
        return {
            "status": "not_ready",
            "dependencies": {
                "database": {
                    "status": "unhealthy",
                    "latency_ms": 1.0,
                    "error": "ConnectionError",
                },
                "redis": {"status": "healthy", "latency_ms": 1.0},
                "searxng": {"status": "healthy", "latency_ms": 1.0},
            },
        }

    monkeypatch.setattr(health_api, "dependency_report", fake_report)
    with TestClient(app) as client:
        response = client.get("/health/ready")

    body = response.text
    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"
    assert "postgresql" not in body
    assert "redis://" not in body
    assert "http://" not in body
