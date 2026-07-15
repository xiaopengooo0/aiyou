"""爱游 — 路书 API 路由。"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.dependencies import get_current_user, get_db
from models.db import Roadbook, RoadbookSegment, Trip, TripDay, TripSegment, User
from models.schemas import RoadbookGenerateRequest, RoadbookOut

router = APIRouter()


@router.post("/{trip_id}/roadbook", response_model=RoadbookOut, status_code=status.HTTP_201_CREATED)
async def generate_roadbook(
    trip_id: str,
    body: RoadbookGenerateRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RoadbookOut:
    """为行程生成路书。"""
    # 验证行程存在
    result = await db.execute(
        select(Trip)
        .options(
            selectinload(Trip.days)
            .selectinload(TripDay.segments)
        )
        .where(Trip.id == uuid.UUID(trip_id), Trip.user_id == user.id)
    )
    trip = result.scalar_one_or_none()
    if trip is None:
        raise HTTPException(status_code=404, detail="行程不存在")

    # 检查是否已有路书
    existing = await db.execute(
        select(Roadbook).where(Roadbook.trip_id == trip.id)
    )
    roadbook = existing.scalar_one_or_none()
    if roadbook:
        # 删除旧路书
        await db.delete(roadbook)
        await db.flush()

    # 创建路书骨架（实际内容由 RoadbookAgent 生成）
    roadbook = Roadbook(trip_id=trip.id, style=body.style)
    db.add(roadbook)
    await db.flush()

    # 为每个路段创建路书段落占位
    for day in trip.days:
        for segment in day.segments:
            seg = RoadbookSegment(
                roadbook_id=roadbook.id,
                trip_segment_id=segment.id,
                title=f"{segment.origin_name} → {segment.destination_name}",
                content="(路书内容将由 AI 生成)",
                tips="",
            )
            db.add(seg)

    await db.commit()
    await db.refresh(roadbook)

    # 重新加载以获取关联数据
    result = await db.execute(
        select(Roadbook)
        .options(selectinload(Roadbook.segments))
        .where(Roadbook.id == roadbook.id)
    )
    roadbook = result.scalar_one()
    return RoadbookOut.model_validate(roadbook)


@router.get("/{trip_id}/roadbook", response_model=RoadbookOut)
async def get_roadbook(
    trip_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RoadbookOut:
    """获取行程的路书。"""
    result = await db.execute(
        select(Roadbook)
        .options(selectinload(Roadbook.segments))
        .join(Trip, Roadbook.trip_id == Trip.id)
        .where(
            Roadbook.trip_id == uuid.UUID(trip_id),
            Trip.user_id == user.id,
        )
    )
    roadbook = result.scalar_one_or_none()
    if roadbook is None:
        raise HTTPException(status_code=404, detail="路书不存在")
    return RoadbookOut.model_validate(roadbook)
