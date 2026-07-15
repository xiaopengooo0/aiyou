"""爱游 — 证据 API 路由。"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from models.db import User
from models.schemas import (
    POIEvidenceOut,
    RouteEvidenceOut,
    RouteQualityOut,
)
from services.content_service import (
    get_poi_evidence,
    get_route_evidence,
    get_route_quality,
)

router = APIRouter()


@router.get("/routes/{route_id}/evidence", response_model=list[RouteEvidenceOut])
async def get_route_evidence_endpoint(
    route_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[RouteEvidenceOut]:
    """获取推荐路线的证据列表。"""
    result = await get_route_evidence(
        route_id=uuid.UUID(route_id),
        db=db,
    )
    if result is None:
        raise HTTPException(status_code=404, detail="推荐路线不存在")
    return result


@router.get("/routes/{route_id}/quality", response_model=RouteQualityOut)
async def get_route_quality_endpoint(
    route_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RouteQualityOut:
    """获取推荐路线的质量评分。"""
    result = await get_route_quality(
        route_id=uuid.UUID(route_id),
        db=db,
    )
    if result is None:
        raise HTTPException(status_code=404, detail="路线质量评分不存在")
    return result


@router.get("/pois/{poi_id}/evidence", response_model=list[POIEvidenceOut])
async def get_poi_evidence_endpoint(
    poi_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[POIEvidenceOut]:
    """获取 POI 推荐的证据列表。"""
    result = await get_poi_evidence(
        poi_recommendation_id=uuid.UUID(poi_id),
        db=db,
    )
    if result is None:
        raise HTTPException(status_code=404, detail="POI 推荐不存在")
    return result
