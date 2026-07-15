"""爱游 — 行程 API 路由。"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.dependencies import get_current_user, get_db
from models.db import Trip, User, TripDay, TripSegment
from models.schemas import TripCreate, TripDetailOut, TripOut, TripUpdate
from services.trip_service import get_trip_detail as get_trip_detail_service

router = APIRouter()


@router.get("", response_model=list[TripOut])
async def list_trips(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[TripOut]:
    """获取当前用户的行程列表。"""
    result = await db.execute(
        select(Trip)
        .where(Trip.user_id == user.id)
        .order_by(Trip.created_at.desc())
    )
    return [TripOut.model_validate(t) for t in result.scalars().all()]


@router.post("", response_model=TripOut, status_code=status.HTTP_201_CREATED)
async def create_trip(
    body: TripCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TripOut:
    """创建行程。"""
    trip = Trip(user_id=user.id, **body.model_dump())
    db.add(trip)
    await db.commit()
    await db.refresh(trip)
    return TripOut.model_validate(trip)


@router.get("/{trip_id}", response_model=TripDetailOut)
async def get_trip(
    trip_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TripDetailOut:
    """获取行程详情（含每日行程和路段）。"""
    result = await db.execute(
        select(Trip.id).where(Trip.id == uuid.UUID(trip_id), Trip.user_id == user.id)
    )
    trip_id_exists = result.scalar_one_or_none()
    if trip_id_exists is None:
        raise HTTPException(status_code=404, detail="行程不存在")

    trip = await get_trip_detail_service(uuid.UUID(trip_id), db)
    if trip is None:
        raise HTTPException(status_code=404, detail="行程不存在")
    return trip


@router.put("/{trip_id}", response_model=TripOut)
async def update_trip(
    trip_id: str,
    body: TripUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TripOut:
    """更新行程。"""
    result = await db.execute(
        select(Trip).where(Trip.id == uuid.UUID(trip_id), Trip.user_id == user.id)
    )
    trip = result.scalar_one_or_none()
    if trip is None:
        raise HTTPException(status_code=404, detail="行程不存在")

    update_data = body.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(trip, key, value)
    await db.commit()
    await db.refresh(trip)
    return TripOut.model_validate(trip)


@router.delete("/{trip_id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
async def delete_trip(
    trip_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    """删除行程。"""
    result = await db.execute(
        select(Trip).where(Trip.id == uuid.UUID(trip_id), Trip.user_id == user.id)
    )
    trip = result.scalar_one_or_none()
    if trip is None:
        raise HTTPException(status_code=404, detail="行程不存在")
    await db.delete(trip)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
