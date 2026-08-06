"""爱游 — 工具注册中心。

将各工具模块的 async 函数包装为同步函数，注册为 Agent 可用的 ToolDef。
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import Any

from agent.base import ToolDef
from tools import content_evidence_tool, map_tool, weather_tool

logger = logging.getLogger(__name__)


# ── 同步包装器 ──
# BaseAgent.run() 是同步的（anthropic SDK 是同步客户端），
# 工具函数是 async 的（使用 httpx.AsyncClient），
# 因此需要用 asyncio.run() 桥接。

def _run_async(coro):
    """在同步上下文中运行 async 函数。"""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        # 已经在 event loop 中（不应该发生在 run_in_executor 里）
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(asyncio.run, coro)
            return future.result(timeout=30)
    else:
        return asyncio.run(coro)


def _log_tool_result(name: str, started_at: float, result: str) -> str:
    """统一记录工具调用结果摘要。"""
    duration_ms = int((time.perf_counter() - started_at) * 1000)
    preview = result.replace("\n", " ")[:200]
    logger.info("Tool wrapper done | name=%s duration_ms=%s preview=%s", name, duration_ms, preview)
    return result


# ── 路线查询 ──
def _get_route(origin: str, destination: str, strategy: int = 0) -> str:
    """查询驾车路线。"""
    started_at = time.perf_counter()
    logger.info("Tool wrapper start | name=get_route origin=%s destination=%s strategy=%s", origin, destination, strategy)
    result = _run_async(map_tool.search_route(origin, destination, strategy))
    return _log_tool_result("get_route", started_at, result)


async def _get_route_async(origin: str, destination: str, strategy: int = 0) -> str:
    started_at = time.perf_counter()
    result = await map_tool.search_route(origin, destination, strategy)
    return _log_tool_result("get_route", started_at, result)


# ── POI 搜索 ──
def _search_poi(keywords: str, location: str = "", city: str = "",
                types: str = "", radius: int = 5000) -> str:
    """搜索附近 POI。"""
    started_at = time.perf_counter()
    logger.info(
        "Tool wrapper start | name=search_poi keywords=%s city=%s location=%s types=%s radius=%s",
        keywords, city, location, types, radius,
    )
    result = _run_async(
        map_tool.search_poi(
            keywords=keywords,
            location=location or None,
            city=city or None,
            types=types or None,
            radius=radius,
        )
    )
    return _log_tool_result("search_poi", started_at, result)


async def _search_poi_async(
    keywords: str,
    location: str = "",
    city: str = "",
    types: str = "",
    radius: int = 5000,
) -> str:
    started_at = time.perf_counter()
    result = await map_tool.search_poi(
        keywords=keywords,
        location=location or None,
        city=city or None,
        types=types or None,
        radius=radius,
    )
    return _log_tool_result("search_poi", started_at, result)


# ── 地理编码 ──
def _geocode(address: str, city: str = "") -> str:
    """地址转经纬度。"""
    started_at = time.perf_counter()
    logger.info("Tool wrapper start | name=geocode address=%s city=%s", address, city)
    result = _run_async(map_tool.geocode(address, city or None))
    return _log_tool_result("geocode", started_at, result)


async def _geocode_async(address: str, city: str = "") -> str:
    started_at = time.perf_counter()
    result = await map_tool.geocode(address, city or None)
    return _log_tool_result("geocode", started_at, result)


# ── 天气查询 ──
def _get_weather(location: str, lang: str = "zh") -> str:
    """查询天气预报。"""
    started_at = time.perf_counter()
    logger.info("Tool wrapper start | name=get_weather location=%s lang=%s", location, lang)
    result = _run_async(weather_tool.get_weather(location, lang))
    return _log_tool_result("get_weather", started_at, result)


async def _get_weather_async(location: str, lang: str = "zh") -> str:
    started_at = time.perf_counter()
    result = await weather_tool.get_weather(location, lang)
    return _log_tool_result("get_weather", started_at, result)


# ── 内容证据搜索 ──
def _search_content_evidence(
    query: str,
    limit: int = 5,
    destination: str = "",
) -> str:
    """搜索内容证据（文章/视频/链接）。"""
    started_at = time.perf_counter()
    logger.info("Tool wrapper start | name=search_content_evidence query=%s limit=%s", query, limit)
    result = _run_async(content_evidence_tool.search_content_evidence(
        query, limit, destination or None,
    ))
    return _log_tool_result("search_content_evidence", started_at, result)


async def _search_content_evidence_async(
    query: str,
    limit: int = 5,
    destination: str = "",
) -> str:
    started_at = time.perf_counter()
    result = await content_evidence_tool.search_content_evidence(
        query, limit, destination or None,
    )
    return _log_tool_result("search_content_evidence", started_at, result)


# ── 行程创建（简化版，返回 JSON 字符串） ──
def _create_trip(trip_name: str, origin: str, destination: str,
                 total_days: int, vehicle_type: str = "燃油车",
                 daily_route_limit: int = 400,
                 itinerary: list[dict[str, Any]] | None = None,
                 planning_basis: dict[str, Any] | None = None) -> str:
    """创建自驾行程规划。

    Args:
        trip_name: 行程名称
        origin: 出发城市
        destination: 目的城市
        total_days: 总天数
        vehicle_type: 车辆类型 (燃油车/纯电/混动)
        daily_route_limit: 每日最大里程(km)
        itinerary: 每日行程列表
    """
    started_at = time.perf_counter()
    result = {
        "trip_name": trip_name,
        "origin": origin,
        "destination": destination,
        "total_days": total_days,
        "vehicle_type": vehicle_type,
        "daily_route_limit": daily_route_limit,
        "itinerary": itinerary or [],
        "planning_basis": planning_basis or {},
    }
    logger.info(
        "Tool wrapper start | name=create_trip trip_name=%s origin=%s destination=%s total_days=%s vehicle_type=%s itinerary_days=%s",
        trip_name,
        origin,
        destination,
        total_days,
        vehicle_type,
        len(itinerary or []),
    )
    return _log_tool_result("create_trip", started_at, json.dumps(result, ensure_ascii=False))


# ── ToolDef 注册 ──

GET_ROUTE_TOOL = ToolDef(
    name="get_route",
    description="查询两地之间的驾车路线，返回距离、用时和路线描述。当用户提到具体城市之间的路线时使用。",
    input_schema=map_tool.SEARCH_ROUTE_TOOL_SCHEMA,
    handler=_get_route,
    async_handler=_get_route_async,
)

SEARCH_POI_TOOL = ToolDef(
    name="search_poi",
    description="搜索附近的景点、餐厅、加油站、充电桩等 POI。当需要推荐沿途景点或查找服务设施时使用。",
    input_schema=map_tool.SEARCH_POI_TOOL_SCHEMA,
    handler=_search_poi,
    async_handler=_search_poi_async,
)

GEOCODE_TOOL = ToolDef(
    name="geocode",
    description="将地址文本转换为经纬度坐标。当需要将城市名或地址转为坐标供其他工具使用时调用。",
    input_schema=map_tool.GEOCODE_TOOL_SCHEMA,
    handler=_geocode,
    async_handler=_geocode_async,
)

GET_WEATHER_TOOL = ToolDef(
    name="get_weather",
    description="查询目的地未来3天的天气预报，包含温度、天气状况和风力。当用户询问天气或规划需要考虑天气因素时使用。",
    input_schema=weather_tool.GET_WEATHER_TOOL_SCHEMA,
    handler=_get_weather,
    async_handler=_get_weather_async,
)

SEARCH_CONTENT_EVIDENCE_TOOL = ToolDef(
    name="search_content_evidence",
    description="搜索与目的地、景点、路线相关的内容证据，包括文章、视频和链接。当需要查找旅行攻略、景点评价、路线推荐等内容支撑时使用。",
    input_schema=content_evidence_tool.SEARCH_CONTENT_EVIDENCE_TOOL_SCHEMA,
    handler=_search_content_evidence,
    async_handler=_search_content_evidence_async,
    version="2",
)

CREATE_TRIP_TOOL = ToolDef(
    name="create_trip",
    description="创建自驾行程规划。当用户确认行程方案后，调用此工具生成结构化的行程数据，包含每日路线、住宿建议和景点推荐。",
    input_schema={
        "type": "object",
        "properties": {
            "trip_name": {
                "type": "string",
                "description": "行程名称，如 '杭州-平潭5日自驾游'",
            },
            "origin": {
                "type": "string",
                "description": "出发城市名",
            },
            "destination": {
                "type": "string",
                "description": "目的地城市名",
            },
            "total_days": {
                "type": "integer",
                "description": "行程总天数",
            },
            "vehicle_type": {
                "type": "string",
                "description": "车辆类型：燃油车/纯电/混动",
                "default": "燃油车",
            },
            "daily_route_limit": {
                "type": "integer",
                "description": "每日最大驾驶里程(km)",
                "default": 400,
            },
            "itinerary": {
                "type": "array",
                "description": "每日行程安排",
                "items": {
                    "type": "object",
                    "properties": {
                        "day": {"type": "integer", "description": "天数编号"},
                        "title": {"type": "string", "description": "当日行程标题"},
                        "description": {"type": "string", "description": "当日行程描述"},
                        "accommodation": {
                            "type": "object",
                            "properties": {
                                "location": {"type": "string"},
                                "description": {"type": "string"},
                            },
                        },
                        "drive_segments": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "origin": {"type": "string", "description": "本段实际出发点；必须与上一段终点一致"},
                                    "destination": {"type": "string", "description": "本段实际停车或游览终点；每个下车景点单独作为终点"},
                                    "distance": {"type": "integer", "description": "通过 get_route 查询得到的本段驾车公里数"},
                                    "duration": {"type": "integer", "description": "通过 get_route 查询得到的本段驾车分钟数"},
                                    "scenic_spots": {
                                        "type": "array",
                                        "items": {"type": "string"},
                                        "description": "仅记录无需停车的沿途景观；实际游览点必须拆成独立路段终点",
                                    },
                                },
                                "required": ["origin", "destination", "distance", "duration"],
                            },
                        },
                    },
                    "required": ["day"],
                },
            },
            "planning_basis": {
                "type": "object",
                "description": "本次攻略覆盖和路线选择依据",
                "properties": {
                    "evidence_queries": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "实际执行过的攻略检索词，至少 2 个",
                    },
                    "candidate_pois": {
                        "type": "array",
                        "description": "比较过的目的地候选 POI，2 天及以上至少 6 个",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string"},
                                "region": {"type": "string"},
                                "selected": {"type": "boolean"},
                                "reason": {"type": "string"},
                            },
                            "required": ["name", "selected", "reason"],
                        },
                    },
                    "evidence_sources": {
                        "type": "array",
                        "description": "路线规划实际采用的数据采集内容来源",
                        "items": {
                            "type": "object",
                            "properties": {
                                "title": {"type": "string"},
                                "url": {"type": "string"},
                                "source_type": {"type": "string"},
                                "used_for": {"type": "string"},
                            },
                            "required": ["title", "url", "used_for"],
                        },
                    },
                    "limitations": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "空数据源、开放状态、潮汐天气等不确定性",
                    },
                },
                "required": ["evidence_queries", "evidence_sources", "candidate_pois", "limitations"],
            },
        },
        "required": ["trip_name", "origin", "destination", "total_days", "itinerary", "planning_basis"],
    },
    handler=_create_trip,
    risk_level="WRITE",
    idempotent=False,
    version="2",
)


# ── 按 Agent 类型分组的工具集 ──

PLANNER_TOOLS: list[ToolDef] = [
    GET_ROUTE_TOOL,
    SEARCH_POI_TOOL,
    GEOCODE_TOOL,
    CREATE_TRIP_TOOL,
    SEARCH_CONTENT_EVIDENCE_TOOL,
]

QA_TOOLS: list[ToolDef] = [
    SEARCH_POI_TOOL,
    GET_WEATHER_TOOL,
    GET_ROUTE_TOOL,
    SEARCH_CONTENT_EVIDENCE_TOOL,
]

ROADBOOK_TOOLS: list[ToolDef] = [
    SEARCH_POI_TOOL,
    GET_WEATHER_TOOL,
]
