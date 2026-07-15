"""爱游 — 用户服务。"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.db import User, UserPreference, Vehicle
from models.schemas import PreferenceUpdate, VehicleCreate


async def ensure_preference(user_id: uuid.UUID, db: AsyncSession) -> UserPreference:
    """确保用户偏好记录存在，不存在则创建默认。"""
    result = await db.execute(
        select(UserPreference).where(UserPreference.user_id == user_id)
    )
    pref = result.scalar_one_or_none()
    if pref is None:
        pref = UserPreference(user_id=user_id)
        db.add(pref)
        await db.commit()
        await db.refresh(pref)
    return pref


async def update_preference(
    user_id: uuid.UUID, body: PreferenceUpdate, db: AsyncSession,
) -> UserPreference:
    """更新用户偏好。"""
    pref = await ensure_preference(user_id, db)
    update_data = body.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(pref, key, value)
    await db.commit()
    await db.refresh(pref)
    return pref


async def create_vehicle(
    user_id: uuid.UUID, body: VehicleCreate, db: AsyncSession,
) -> Vehicle:
    """创建车辆。"""
    vehicle = Vehicle(user_id=user_id, **body.model_dump())
    db.add(vehicle)
    await db.commit()
    await db.refresh(vehicle)
    return vehicle
