"""Liveness, readiness, and dependency health endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from services.health_service import dependency_report
from app.config import settings

router = APIRouter(tags=["健康检查"])


@router.get("/health")
@router.get("/health/live")
async def live() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/dependencies")
async def dependencies() -> dict[str, Any]:
    return await dependency_report()


@router.get("/health/ready")
async def ready(request: Request) -> JSONResponse:
    report = await dependency_report()
    if settings.COLLECTION_WORKER_ENABLED:
        worker = getattr(request.app.state, "collection_worker", None)
        worker_healthy = worker is not None and worker.running
        report["runtime"] = {
            "collection_worker": {
                "status": "healthy" if worker_healthy else "unhealthy",
            }
        }
        if not worker_healthy:
            report["status"] = "not_ready"
    status_code = 200 if report["status"] == "ready" else 503
    return JSONResponse(status_code=status_code, content=report)
