"""爱游 — 行程数据库操作工具。"""

from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.db import Trip, TripDay, TripSegment


async def get_trip_detail(trip_id: str, db: AsyncSession) -> str:
    """获取行程详情（含每日行程和路段）。

    Args:
        trip_id: 行程 UUID
        db: 数据库会话
    """
    try:
        tid = uuid.UUID(trip_id)
    except ValueError:
        return f"无效的行程 ID: {trip_id}"

    result = await db.execute(
        select(Trip).where(Trip.id == tid)
    )
    trip = result.scalar_one_or_none()
    if not trip:
        return f"未找到行程: {trip_id}"

    # 序列化行程数据
    data = {
        "id": str(trip.id),
        "title": trip.title,
        "origin": trip.origin_name,
        "destination": trip.destination_name,
        "start_date": str(trip.start_date) if trip.start_date else None,
        "end_date": str(trip.end_date) if trip.end_date else None,
        "total_distance_km": trip.total_distance_km,
        "status": trip.status.value if trip.status else None,
        "days": [],
    }

    for day in sorted(trip.days, key=lambda d: d.day_index):
        day_data = {
            "day_index": day.day_index,
            "date": str(day.date) if day.date else None,
            "summary": day.summary,
            "stay_city": day.stay_city,
            "segments": [],
        }
        for seg in sorted(day.segments, key=lambda s: s.segment_index):
            seg_data = {
                "segment_index": seg.segment_index,
                "origin": seg.origin_name,
                "destination": seg.destination_name,
                "distance_km": seg.distance_km,
                "duration_minutes": seg.duration_minutes,
            }
            day_data["segments"].append(seg_data)
        data["days"].append(day_data)

    return json.dumps(data, ensure_ascii=False, indent=2)


async def create_trip(
    trip_data: dict[str, Any],
    user_id: uuid.UUID,
    db: AsyncSession,
) -> str:
    """创建行程。

    Args:
        trip_data: 结构化行程数据
        user_id: 用户 UUID
        db: 数据库会话
    """
    trip = Trip(
        user_id=user_id,
        title=trip_data.get("title", "未命名行程"),
        origin_name=trip_data.get("origin_name", ""),
        destination_name=trip_data.get("destination_name", ""),
        start_date=trip_data.get("start_date"),
        end_date=trip_data.get("end_date"),
        budget=trip_data.get("budget"),
        constraints=trip_data.get("constraints"),
        raw_plan=trip_data,
    )
    db.add(trip)

    # 创建每日行程和路段
    for day_data in trip_data.get("days", []):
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
            segment = TripSegment(
                trip_day=trip_day,
                segment_index=seg_data.get("segment_index", 1),
                origin_name=seg_data.get("origin_name", ""),
                destination_name=seg_data.get("destination_name", ""),
                distance_km=seg_data.get("distance_km"),
                duration_minutes=seg_data.get("duration_minutes"),
                notes=seg_data.get("notes"),
            )
            db.add(segment)

    await db.commit()
    await db.refresh(trip)
    return json.dumps({"trip_id": str(trip.id), "title": trip.title}, ensure_ascii=False)


# ── Anthropic Tool Schema ──

GET_TRIP_DETAIL_SCHEMA = {
    "type": "object",
    "properties": {
        "trip_id": {"type": "string", "description": "行程 UUID"},
    },
    "required": ["trip_id"],
}

CREATE_TRIP_SCHEMA = {
    "type": "object",
    "properties": {
        "trip_data": {"type": "object", "description": "结构化行程数据"},
    },
    "required": ["trip_data"],
}
