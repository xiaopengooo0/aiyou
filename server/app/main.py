"""爱游 — FastAPI 应用入口。

启动方式:
    # 开发模式（自动重载 + 彩色日志）
    python -m app.main

    # 或通过 uvicorn
    uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

import logging
import sys

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings

# ── 日志配置 ──
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s │ %(levelname)-7s │ %(name)s │ %(message)s",
    datefmt="%H:%M:%S",
    stream=sys.stdout,
)
# 降低第三方库噪音
for _name in ("httpcore", "httpx", "asyncio", "sqlalchemy.engine"):
    logging.getLogger(_name).setLevel(logging.WARNING)

logger = logging.getLogger("aiyou")

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
)

# ── CORS ──
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Health Check ──
@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


# ── 路由挂载 ──
from api.v1 import auth, chat, collection, content, crawler, evidence, poi, roadbook, route, trip, user
from fastapi import WebSocket

app.include_router(auth.router,     prefix="/api/v1/auth",     tags=["认证"])
app.include_router(user.router,     prefix="/api/v1/users",    tags=["用户"])
app.include_router(trip.router,     prefix="/api/v1/trips",    tags=["行程"])
app.include_router(roadbook.router, prefix="/api/v1/trips",    tags=["路书"])
app.include_router(chat.router,     prefix="/api/v1/chat",     tags=["对话"])
app.include_router(poi.router,      prefix="/api/v1/pois",     tags=["POI搜索"])
app.include_router(route.router,   prefix="/api/v1/routes",   tags=["推荐路线"])
app.include_router(content.router,  prefix="/api/v1/content",  tags=["内容来源"])
app.include_router(collection.router, prefix="/api/v1/collection", tags=["采集任务"])
app.include_router(crawler.router,   prefix="/api/v1/crawler",    tags=["数据采集"])
app.include_router(evidence.router,  prefix="/api/v1/evidence",   tags=["证据"])


# ── WebSocket ──
from api.ws.chat_handler import chat_websocket_handler

@app.websocket("/api/v1/chat/sessions/{session_id}/stream")
async def ws_chat(ws: WebSocket, session_id: str) -> None:
    await chat_websocket_handler(ws, session_id)


# ── 直接启动 ──
if __name__ == "__main__":
    import uvicorn

    logger.info("Starting %s v%s on http://0.0.0.0:8000", settings.APP_NAME, settings.APP_VERSION)
    logger.info("Debug mode: %s  |  API docs: http://localhost:8000/docs", settings.DEBUG)
    logger.info("Model: %s  |  Base URL: %s", settings.MODEL_ID, settings.ANTHROPIC_BASE_URL or "(default)")

    # 调试模式下禁用reload以确保断点正常工作
    use_reload = settings.DEBUG and not sys.gettrace()
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=use_reload,
        log_level="debug" if settings.DEBUG else "info",
    )
