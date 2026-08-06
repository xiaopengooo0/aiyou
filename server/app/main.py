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
from pathlib import Path

# PyCharm 的“脚本路径”运行方式只会把 server/app 放入 sys.path，
# 无法解析项目内的 app.* / api.* 顶层包。直接调试本文件时补入
# server 根目录；通过 uvicorn 或模块方式启动时不会修改导入路径。
if __package__ in {None, ""}:
    _server_root = str(Path(__file__).resolve().parents[1])
    if _server_root not in sys.path:
        sys.path.insert(0, _server_root)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.lifespan import lifespan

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
    lifespan=lifespan,
)

# ── CORS ──
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── 路由挂载 ──
from api import health
from api.v1 import auth, chat, collection, content, crawler, evidence, poi, roadbook, route, trip, user
from fastapi import WebSocket

app.include_router(health.router)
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

    # 直接执行本文件主要用于 IDE 调试：始终运行当前 app 对象并禁用
    # reloader，避免 PyCharm 调试父进程只绑定端口却未启动监听子进程。
    # 需要热更新时使用 CLI：uvicorn --app-dir server app.main:app --reload。
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="debug" if settings.DEBUG else "info",
    )
