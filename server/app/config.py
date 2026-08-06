"""爱游 — 应用配置（pydantic-settings）。"""

from __future__ import annotations

from pathlib import Path
from typing import Literal, Self

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# server/.env 的绝对路径，无论 CWD 在哪里都能正确加载
_SERVER_DIR = Path(__file__).resolve().parent.parent
_ENV_FILE = _SERVER_DIR / ".env"


class Settings(BaseSettings):
    # ── 应用 ──
    APP_NAME: str = "爱游 API"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: Literal["development", "test", "production"] = "development"
    DEBUG: bool = True
    HEALTHCHECK_TIMEOUT_SECONDS: float = 3.0
    AGENT_TOOL_TIMEOUT_SECONDS: float = 45.0
    AGENT_MODEL_TIMEOUT_SECONDS: float = 90.0
    AGENT_RUN_TIMEOUT_SECONDS: float = 180.0
    AGENT_MAX_STEPS: int = 8
    LLM_EXTRACTION_MAX_CHARS: int = 30000
    COLLECTION_WORKER_ENABLED: bool = True
    COLLECTION_WORKER_POLL_SECONDS: float = 2.0
    COLLECTION_WORKER_LEASE_SECONDS: int = 90
    COLLECTION_WORKER_HEARTBEAT_SECONDS: float = 20.0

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
    MEDIACRAWLER_URL: str = "http://127.0.0.1:8080"
    MEDIACRAWLER_LOGIN_TYPE: Literal["cookie", "qrcode", "phone"] = "cookie"
    MEDIACRAWLER_HEADLESS: bool = True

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

    @model_validator(mode="after")
    def validate_production_safety(self) -> Self:
        if self.ENVIRONMENT != "production":
            return self
        if self.DEBUG:
            raise ValueError("production environment must disable DEBUG")
        if (
            self.JWT_SECRET_KEY == "change-me-in-production"
            or len(self.JWT_SECRET_KEY) < 32
        ):
            raise ValueError("production JWT_SECRET_KEY must be at least 32 characters")
        return self

    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
