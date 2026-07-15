"""爱游 — 应用配置（pydantic-settings）。"""

from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# server/.env 的绝对路径，无论 CWD 在哪里都能正确加载
_SERVER_DIR = Path(__file__).resolve().parent.parent
_ENV_FILE = _SERVER_DIR / ".env"


class Settings(BaseSettings):
    # ── 应用 ──
    APP_NAME: str = "爱游 API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # ── 数据库 ──
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/aiyou"

    # ── Redis ──
    REDIS_URL: str = "redis://localhost:6379/0"

    # ── JWT ──
    JWT_SECRET_KEY: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080  # 7 天
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # ── LLM ──
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_BASE_URL: str | None = None
    MODEL_ID: str = "glm-5.1"

    # ── SearXNG ──
    SEARXNG_URL: str = "http://localhost:8081"

    # ── 外部 API ──
    AMAP_API_KEY: str = ""  # 高德地图
    QWEATHER_API_KEY: str = ""  # 和风天气
    SMS_ACCESS_KEY: str = ""  # 短信服务
    SMS_SECRET_KEY: str = ""
    SMS_SIGN_NAME: str = "爱游"
    SMS_TEMPLATE_CODE: str = ""

    # ── CORS ──
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
    ]

    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
