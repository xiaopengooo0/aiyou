"""爱游 — POI 搜索 API 路由。"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Query

from app.dependencies import get_current_user_optional
from models.db import User
from pydantic import BaseModel
from tools.map_tool import search_poi_raw

router = APIRouter()
logger = logging.getLogger(__name__)


class POISearchResult(BaseModel):
    name: str
    type: str
    address: str
    location: str
    lat: str
    lng: str
    tel: str


class POISearchResponse(BaseModel):
    keyword: str
    city: str | None = None
    total: int
    pois: list[POISearchResult]


def _normalize_tel(value: object) -> str:
    """Normalize upstream POI tel values into a stable string."""
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return " / ".join(str(item) for item in value if item)
    if value is None:
        return ""
    return str(value)


@router.get("/search", response_model=POISearchResponse)
async def search_pois(
    keywords: str = Query(..., min_length=1, description="搜索关键词"),
    city: str | None = Query(None, description="城市名"),
    location: str | None = Query(None, description="中心点经纬度 lng,lat"),
    radius: int = Query(5000, ge=100, le=50000, description="搜索半径(米)"),
    types: str | None = Query(None, description="POI类型"),
    user: User | None = Depends(get_current_user_optional),
) -> POISearchResponse:
    """POI 搜索 — 返回结构化数据供前端页面使用。"""
    try:
        results = await search_poi_raw(
            keywords=keywords,
            location=location,
            city=city,
            types=types,
            radius=radius,
        )
        pois = [
            POISearchResult(
                name=r["name"],
                type=r["type"],
                address=r["address"],
                location=r["location"],
                lat=r["lat"],
                lng=r["lng"],
                tel=_normalize_tel(r.get("tel")),
            )
            for r in results
        ]
        return POISearchResponse(
            keyword=keywords,
            city=city,
            total=len(pois),
            pois=pois,
        )
    except HTTPException:
        raise
    except Exception:
        logger.exception(
            "POI search failed | keywords=%s city=%s location=%s types=%s radius=%s user_id=%s",
            keywords,
            city,
            location,
            types,
            radius,
            getattr(user, "id", None),
        )
        raise
