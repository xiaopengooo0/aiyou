"""爱游 — 认证 API 路由。"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from jose import jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.dependencies import get_current_user, get_db
from models.db import User
from models.schemas import LoginRequest, RefreshRequest, SMSRequest, TokenResponse

router = APIRouter()

# ── 简易验证码存储（生产环境用 Redis） ──
_sms_codes: dict[str, str] = {}


def _create_tokens(user_id: uuid.UUID) -> TokenResponse:
    now = datetime.now(timezone.utc)
    access_exp = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    refresh_exp = now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

    access_token = jwt.encode(
        {"sub": str(user_id), "exp": access_exp, "type": "access"},
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    refresh_token = jwt.encode(
        {"sub": str(user_id), "exp": refresh_exp, "type": "refresh"},
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    return TokenResponse(access_token=access_token, refresh_token=refresh_token)


@router.post("/sms/send")
async def send_sms(req: SMSRequest) -> dict[str, str]:
    """发送短信验证码。"""
    # MVP: 直接返回验证码，生产环境调用短信服务商
    code = "123456"
    _sms_codes[req.phone] = code
    return {"message": "验证码已发送", "code": code if settings.DEBUG else "***"}


@router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    """手机号 + 验证码登录。"""
    # 验证码校验
    stored_code = _sms_codes.get(req.phone)
    if not stored_code or stored_code != req.code:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="验证码错误",
        )
    _sms_codes.pop(req.phone, None)

    # 查找或创建用户
    result = await db.execute(select(User).where(User.phone == req.phone))
    user = result.scalar_one_or_none()
    if user is None:
        user = User(phone=req.phone, nickname=f"用户{req.phone[-4:]}")
        db.add(user)
        await db.commit()
        await db.refresh(user)

    return _create_tokens(user.id)


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(req: RefreshRequest) -> TokenResponse:
    """刷新 Token。"""
    try:
        payload = jwt.decode(
            req.refresh_token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="无效的刷新令牌")
        user_id = uuid.UUID(payload["sub"])
    except Exception:
        raise HTTPException(status_code=401, detail="无效的刷新令牌")

    return _create_tokens(user_id)


@router.get("/me", response_model=dict)
async def get_me(user: User = Depends(get_current_user)) -> dict:
    """获取当前用户信息（快捷方式，正式用 user router）。"""
    return {
        "id": str(user.id),
        "phone": user.phone,
        "nickname": user.nickname,
    }
