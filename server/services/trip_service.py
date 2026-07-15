"""爱游 — 行程服务。"""

from __future__ import annotations

import logging
import uuid
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.db import Trip, TripDay, TripSegment
from models.schemas import TripCreate, TripDetailOut, TripOut, TripUpdate

logger = logging.getLogger(__name__)

_VAGUE_LOCATION_KEYWORDS = (
    "住宿地",
    "酒店",
    "民宿",
    "公寓",
    "客栈",
    "服务区",
    "返程",
    "住处",
)


def _is_vague_location(name: str) -> bool:
    normalized = (name or "").strip()
    if not normalized:
        return True
    return any(keyword in normalized for keyword in _VAGUE_LOCATION_KEYWORDS)


async def get_user_trips(user_id: uuid.UUID, db: AsyncSession) -> list[TripOut]:
    """获取用户的所有行程。"""
    result = await db.execute(
        select(Trip)
        .where(Trip.user_id == user_id)
        .order_by(Trip.created_at.desc())
    )
    return [TripOut.model_validate(t) for t in result.scalars().all()]


async def get_trip_detail(trip_id: uuid.UUID, db: AsyncSession) -> TripDetailOut | None:
    """获取行程详情（含关联数据）。"""
    result = await db.execute(
        select(Trip)
        .options(
            selectinload(Trip.days)
            .selectinload(TripDay.segments)
            .selectinload(TripSegment.poi_recommendations)
        )
        .where(Trip.id == trip_id)
    )
    trip = result.scalar_one_or_none()
    if trip is None:
        return None

    await _ensure_trip_coordinates(trip, db)
    return TripDetailOut.model_validate(trip)


async def _geocode_fill(
    name: str,
    lat: Any,
    lng: Any,
    city: str | None = None,
) -> tuple[Decimal | None, Decimal | None]:
    """如果缺少坐标，自动补全。

    当 *city* 可用时，优先用 search_poi_raw 按城市上下文精确匹配，
    找不到再回退到 geocode_raw（同时传入 city 缩小范围）。
    当 *city* 为 None 时行为与改版前完全一致。
    """
    if lat is not None and lng is not None:
        return Decimal(str(lat)), Decimal(str(lng))
    if not name or _is_vague_location(name):
        return None, None

    # ── POI-first path (only when city hint is available) ──
    if city:
        try:
            from tools.map_tool import search_poi_raw

            pois = await search_poi_raw(name, city=city)
            if pois:
                best = pois[0]
                if best.get("lat") and best.get("lng"):
                    logger.info(
                        "geocode_fill POI hit | name=%s city=%s → %s,%s",
                        name, city, best["lng"], best["lat"],
                    )
                    return Decimal(best["lat"]), Decimal(best["lng"])
        except Exception as e:
            logger.warning("geocode_fill POI failed for '%s' city=%s: %s", name, city, e)

    # ── geocode fallback ──
    try:
        from tools.map_tool import geocode_raw

        result = await geocode_raw(name, city=city)
        if result and result.get("lat") and result.get("lng"):
            return Decimal(result["lat"]), Decimal(result["lng"])
    except Exception as e:
        logger.warning("geocode_fill failed for '%s': %s", name, e)
    return None, None


async def _route_polyline_fill(
    origin_lng: Decimal | None,
    origin_lat: Decimal | None,
    destination_lng: Decimal | None,
    destination_lat: Decimal | None,
    existing_polyline: str | None,
    expected_distance_km: int | None = None,
) -> str | None:
    """如果缺少路线折线，自动调用 search_route_raw 补全。"""
    if existing_polyline:
        return existing_polyline
    if None in (origin_lng, origin_lat, destination_lng, destination_lat):
        return None
    try:
        from tools.map_tool import search_route_raw

        route = await search_route_raw(
            origin=f"{origin_lng},{origin_lat}",
            destination=f"{destination_lng},{destination_lat}",
        )
        if route and route.get("polyline"):
            if expected_distance_km:
                actual_distance_km = int(route.get("distance_m", 0)) / 1000
                # 若自动算路距离与对话里该段距离偏差过大，视为错误推断，不采用
                if actual_distance_km <= 0:
                    return None
                deviation_ratio = abs(actual_distance_km - expected_distance_km) / expected_distance_km
                if deviation_ratio > 0.35:
                    logger.warning(
                        "route_polyline rejected by distance mismatch | expected_km=%s actual_km=%.1f origin=%s,%s destination=%s,%s",
                        expected_distance_km,
                        actual_distance_km,
                        origin_lng,
                        origin_lat,
                        destination_lng,
                        destination_lat,
                    )
                    return None
            return route["polyline"]
    except Exception as e:
        logger.warning(
            "route_polyline_fill failed | origin=%s,%s destination=%s,%s err=%s",
            origin_lng,
            origin_lat,
            destination_lng,
            destination_lat,
            e,
        )
    return None


def _clear_if_vague_segment(segment: TripSegment) -> bool:
    """对于模糊占位地点，清掉异常坐标和折线，避免地图被错误拉远。"""
    changed = False
    if _is_vague_location(segment.origin_name):
        if segment.origin_lat is not None or segment.origin_lng is not None:
            segment.origin_lat = None
            segment.origin_lng = None
            changed = True
    if _is_vague_location(segment.destination_name):
        if segment.destination_lat is not None or segment.destination_lng is not None:
            segment.destination_lat = None
            segment.destination_lng = None
            changed = True
    if _is_vague_location(segment.origin_name) or _is_vague_location(segment.destination_name):
        if segment.route_polyline:
            segment.route_polyline = None
            changed = True
    return changed


async def _ensure_trip_coordinates(trip: Trip, db: AsyncSession) -> None:
    """懒加载补全已有行程的坐标，确保地图可展示。"""
    changed = False

    if trip.origin_lat is None or trip.origin_lng is None:
        origin_lat, origin_lng = await _geocode_fill(
            trip.origin_name, trip.origin_lat, trip.origin_lng,
        )
        if origin_lat is not None and origin_lng is not None:
            trip.origin_lat = origin_lat
            trip.origin_lng = origin_lng
            changed = True

    # Use destination_name as city hint for trip destination
    dest_city = (trip.destination_name or "").strip() or None
    if trip.destination_lat is None or trip.destination_lng is None:
        destination_lat, destination_lng = await _geocode_fill(
            trip.destination_name, trip.destination_lat, trip.destination_lng,
            city=dest_city,
        )
        if destination_lat is not None and destination_lng is not None:
            trip.destination_lat = destination_lat
            trip.destination_lng = destination_lng
            changed = True

    for day in trip.days:
        # Derive per-day city hint: stay_city first, then trip destination name
        day_city = (day.stay_city or "").strip() or dest_city
        for segment in day.segments:
            if _clear_if_vague_segment(segment):
                changed = True

            if segment.origin_lat is None or segment.origin_lng is None:
                seg_origin_lat, seg_origin_lng = await _geocode_fill(
                    segment.origin_name, segment.origin_lat, segment.origin_lng,
                    city=day_city,
                )
                if seg_origin_lat is not None and seg_origin_lng is not None:
                    segment.origin_lat = seg_origin_lat
                    segment.origin_lng = seg_origin_lng
                    changed = True

            if segment.destination_lat is None or segment.destination_lng is None:
                seg_destination_lat, seg_destination_lng = await _geocode_fill(
                    segment.destination_name, segment.destination_lat, segment.destination_lng,
                    city=day_city,
                )
                if seg_destination_lat is not None and seg_destination_lng is not None:
                    segment.destination_lat = seg_destination_lat
                    segment.destination_lng = seg_destination_lng
                    changed = True

            if not segment.route_polyline:
                route_polyline = await _route_polyline_fill(
                    segment.origin_lng,
                    segment.origin_lat,
                    segment.destination_lng,
                    segment.destination_lat,
                    segment.route_polyline,
                    segment.distance_km,
                )
                if route_polyline:
                    segment.route_polyline = route_polyline
                    changed = True

    if changed:
        await db.commit()


async def create_trip_from_plan(
    user_id: uuid.UUID,
    plan_data: dict[str, Any],
    db: AsyncSession,
) -> Trip:
    """从 AI 规划结果创建行程。自动补全缺失的坐标。"""
    origin_name = plan_data.get("origin_name", "")
    destination_name = plan_data.get("destination_name", "")
    dest_city = (destination_name or "").strip() or None

    # 自动补全起终点坐标
    origin_lat, origin_lng = await _geocode_fill(
        origin_name, plan_data.get("origin_lat"), plan_data.get("origin_lng"),
    )
    dest_lat, dest_lng = await _geocode_fill(
        destination_name, plan_data.get("destination_lat"), plan_data.get("destination_lng"),
        city=dest_city,
    )

    trip = Trip(
        user_id=user_id,
        title=plan_data.get("title", "未命名行程"),
        origin_name=origin_name,
        origin_lat=origin_lat,
        origin_lng=origin_lng,
        destination_name=destination_name,
        destination_lat=dest_lat,
        destination_lng=dest_lng,
        start_date=plan_data.get("start_date"),
        end_date=plan_data.get("end_date"),
        budget=plan_data.get("budget"),
        constraints=plan_data.get("constraints"),
        raw_plan=plan_data,
    )
    db.add(trip)

    for day_data in plan_data.get("days", []):
        # Derive per-day city hint: stay_city first, then trip destination
        day_city = (day_data.get("stay_city") or "").strip() or dest_city

        trip_day = TripDay(
            trip=trip,
            day_index=day_data.get("day_index", 1),
            date=day_data.get("date"),
            summary=day_data.get("summary"),
            total_distance_km=day_data.get("total_distance_km"),
            total_duration_hours=day_data.get("total_duration_hours"),
            stay_city=day_data.get("stay_city"),
        )
        db.add(trip_day)

        for seg_data in day_data.get("segments", []):
            seg_origin = seg_data.get("origin_name", "")
            seg_dest = seg_data.get("destination_name", "")

            # 自动补全路段坐标（带城市上下文）
            seg_o_lat, seg_o_lng = await _geocode_fill(
                seg_origin, seg_data.get("origin_lat"), seg_data.get("origin_lng"),
                city=day_city,
            )
            seg_d_lat, seg_d_lng = await _geocode_fill(
                seg_dest, seg_data.get("destination_lat"), seg_data.get("destination_lng"),
                city=day_city,
            )

            route_polyline = await _route_polyline_fill(
                seg_o_lng,
                seg_o_lat,
                seg_d_lng,
                seg_d_lat,
                seg_data.get("route_polyline"),
                seg_data.get("distance_km"),
            )

            segment = TripSegment(
                trip_day=trip_day,
                segment_index=seg_data.get("segment_index", 1),
                origin_name=seg_origin,
                origin_lat=seg_o_lat,
                origin_lng=seg_o_lng,
                destination_name=seg_dest,
                destination_lat=seg_d_lat,
                destination_lng=seg_d_lng,
                distance_km=seg_data.get("distance_km"),
                duration_minutes=seg_data.get("duration_minutes"),
                route_polyline=route_polyline,
                notes=seg_data.get("notes"),
            )
            db.add(segment)

    await db.commit()
    await db.refresh(trip)
    return trip
