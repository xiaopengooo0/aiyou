"""爱游 — 数据采集管理 API 路由。

代理 MediaCrawler FastAPI 服务，提供统一的采集管理接口：
- 启动/停止采集任务
- 查询采集状态和日志
- 获取采集结果数据
- 一键采集入库
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import httpx
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from app.config import settings

logger = logging.getLogger("aiyou.crawler")

router = APIRouter()

# ────────────────────────────────────────────
# Config
# ────────────────────────────────────────────

_MC_BASE_URL = settings.MEDIACRAWLER_URL.rstrip("/")
_MC_TIMEOUT = 30


# ────────────────────────────────────────────
# Schemas
# ────────────────────────────────────────────


class CrawlStartRequest(BaseModel):
    """启动采集请求。"""
    platform: str = Field(..., description="平台: xhs | zhihu | bili | dy | wb | tieba")
    keywords: str = Field(..., description="搜索关键词")
    login_type: str = Field("cookie", description="登录方式: cookie | qrcode")
    cookies: str = Field("", description="平台 Cookie 字符串")
    max_notes: int = Field(15, description="最大采集条数", ge=1, le=100)
    enable_comments: bool = Field(False, description="是否采集评论")
    headless: bool = Field(True, description="是否无头模式")


class CrawlStartResponse(BaseModel):
    status: str
    message: str


class CrawlStatusResponse(BaseModel):
    status: str
    platform: str | None = None
    crawler_type: str | None = None
    started_at: str | None = None
    error_message: str | None = None


class CrawlDataFile(BaseModel):
    name: str
    path: str
    size: int
    modified_at: float
    record_count: int | None = None
    type: str


class CrawlDataResponse(BaseModel):
    files: list[CrawlDataFile]


class CrawlDataPreview(BaseModel):
    data: list[dict[str, Any]]
    total: int


class CrawlLogEntry(BaseModel):
    id: int
    timestamp: str
    level: str
    message: str


class CrawlLogsResponse(BaseModel):
    logs: list[CrawlLogEntry]


class HealthResponse(BaseModel):
    aiyou: str
    mediacrawler: str


class PlatformInfo(BaseModel):
    value: str
    label: str


class PlatformsResponse(BaseModel):
    platforms: list[PlatformInfo]


# ────────────────────────────────────────────
# Helper
# ────────────────────────────────────────────


async def _mc_request(
    method: str,
    path: str,
    *,
    json_data: dict | None = None,
    params: dict | None = None,
    timeout: int = _MC_TIMEOUT,
) -> Any:
    """向 MediaCrawler API 发送请求。"""
    url = f"{_MC_BASE_URL}{path}"
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            if method == "GET":
                resp = await client.get(url, params=params)
            elif method == "POST":
                resp = await client.post(url, json=json_data)
            else:
                raise ValueError(f"Unsupported method: {method}")
            resp.raise_for_status()
            return resp.json()
    except httpx.ConnectError as exc:
        raise HTTPException(
            status_code=503,
            detail=f"MediaCrawler 服务不可达 ({_MC_BASE_URL})，请先启动 MediaCrawler API",
        ) from exc
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=exc.response.status_code,
            detail=exc.response.text[:500],
        ) from exc


# ────────────────────────────────────────────
# Routes
# ────────────────────────────────────────────


@router.get("/health", response_model=HealthResponse)
async def get_health():
    """检查爱游和 MediaCrawler 服务状态。"""
    mc_status = "unavailable"
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            resp = await client.get(f"{_MC_BASE_URL}/api/health")
            if resp.status_code == 200:
                mc_status = "ok"
    except Exception:
        pass
    return HealthResponse(aiyou="ok", mediacrawler=mc_status)


@router.get("/platforms", response_model=PlatformsResponse)
async def get_platforms():
    """获取支持的平台列表。"""
    data = await _mc_request("GET", "/api/config/platforms")
    return PlatformsResponse(
        platforms=[PlatformInfo(**p) for p in data.get("platforms", [])]
    )


@router.post("/start", response_model=CrawlStartResponse)
async def start_crawl(body: CrawlStartRequest):
    """启动采集任务。"""
    payload = {
        "platform": body.platform,
        "login_type": body.login_type,
        "crawler_type": "search",
        "keywords": body.keywords,
        "cookies": body.cookies,
        "save_option": "json",
        "enable_comments": body.enable_comments,
        "enable_sub_comments": False,
        "headless": body.headless,
        "start_page": 1,
    }
    result = await _mc_request("POST", "/api/crawler/start", json_data=payload)
    return CrawlStartResponse(**result)


@router.post("/stop")
async def stop_crawl():
    """停止当前采集任务。"""
    return await _mc_request("POST", "/api/crawler/stop")


@router.get("/status", response_model=CrawlStatusResponse)
async def get_crawl_status():
    """获取当前采集任务状态。"""
    data = await _mc_request("GET", "/api/crawler/status")
    return CrawlStatusResponse(**data)


@router.get("/logs", response_model=CrawlLogsResponse)
async def get_crawl_logs(limit: int = Query(50, ge=1, le=500)):
    """获取采集日志。"""
    data = await _mc_request("GET", "/api/crawler/logs", params={"limit": limit})
    return CrawlLogsResponse(
        logs=[CrawlLogEntry(**log) for log in data.get("logs", [])]
    )


@router.get("/data/files", response_model=CrawlDataResponse)
async def get_data_files(
    platform: str | None = Query(None),
    file_type: str | None = Query(None),
):
    """获取采集结果文件列表。"""
    params: dict[str, Any] = {}
    if platform:
        params["platform"] = platform
    if file_type:
        params["file_type"] = file_type
    data = await _mc_request("GET", "/api/data/files", params=params)
    return CrawlDataResponse(
        files=[CrawlDataFile(**f) for f in data.get("files", [])]
    )


@router.get("/data/files/{file_path:path}", response_model=CrawlDataPreview)
async def get_data_preview(
    file_path: str,
    limit: int = Query(100, ge=1, le=1000),
):
    """预览采集结果文件内容。"""
    data = await _mc_request(
        "GET",
        f"/api/data/files/{file_path}",
        params={"preview": True, "limit": limit},
    )
    return CrawlDataPreview(
        data=data.get("data", []),
        total=data.get("total", 0),
    )


@router.get("/data/stats")
async def get_data_stats():
    """获取采集数据统计。"""
    return await _mc_request("GET", "/api/data/stats")
