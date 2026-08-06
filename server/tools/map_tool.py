"""爱游 — 高德地图工具。"""

from __future__ import annotations

import logging

import httpx

from app.config import settings

AMAP_BASE = "https://restapi.amap.com/v3"
logger = logging.getLogger(__name__)


async def search_route(
    origin: str,
    destination: str,
    strategy: int = 0,
) -> str:
    """驾车路线规划。

    Args:
        origin: 起点经纬度 "lng,lat" 或地名
        destination: 终点经纬度 "lng,lat" 或地名
        strategy: 路线策略 0=最快 1=最短 2=避高速
    """
    params = {
        "key": settings.AMAP_API_KEY,
        "origin": origin,
        "destination": destination,
        "extensions": "all",
        "strategy": strategy,
    }
    logger.info(
        "AMAP search_route start | origin=%s destination=%s strategy=%s key_configured=%s",
        origin,
        destination,
        strategy,
        bool(settings.AMAP_API_KEY),
    )
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(f"{AMAP_BASE}/direction/driving", params=params)
        data = resp.json()
    logger.info(
        "AMAP search_route response | http=%s status=%s info=%s infocode=%s",
        resp.status_code,
        data.get("status"),
        data.get("info"),
        data.get("infocode"),
    )
    if data.get("status") != "1":
        return (
            f"高德路线查询失败: info={data.get('info', 'unknown error')} "
            f"infocode={data.get('infocode', '-') }"
        )
    route = data.get("route", {})
    paths = route.get("paths", [])
    logger.info("AMAP search_route parsed | path_count=%s", len(paths))
    if not paths:
        return "未找到可用路线"
    best = paths[0]
    distance = int(best.get("distance", 0))
    duration = int(best.get("duration", 0))
    tolls = float(best.get("tolls", 0))
    steps = []
    for step in best.get("steps", []):
        steps.append(step.get("instruction", ""))
    logger.info(
        "AMAP search_route success | distance_km=%.1f duration_min=%s tolls=%s step_count=%s",
        distance / 1000,
        duration // 60,
        tolls,
        len(best.get("steps", [])),
    )
    return (
        f"距离: {distance}m ({distance / 1000:.1f}km), "
        f"预计用时: {duration // 60}分钟, "
        f"过路费: ¥{tolls:.0f}\n"
        f"路线: {' → '.join(steps[:5])}"
    )


async def search_route_raw(
    origin: str,
    destination: str,
    strategy: int = 0,
) -> dict | None:
    """驾车路线规划 — 返回结构化数据。

    Returns dict with keys:
        origin, destination, distance_m, duration_s, tolls,
        polyline (semicolon-separated "lng,lat" string),
        steps (list of instruction strings)
    Returns None on failure.
    """
    params = {
        "key": settings.AMAP_API_KEY,
        "origin": origin,
        "destination": destination,
        "extensions": "all",
        "strategy": strategy,
    }
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(f"{AMAP_BASE}/direction/driving", params=params)
        data = resp.json()
    if data.get("status") != "1":
        logger.warning("search_route_raw failed: %s", data.get("info"))
        return None
    paths = data.get("route", {}).get("paths", [])
    if not paths:
        return None
    best = paths[0]
    polyline_parts: list[str] = []
    step_instructions: list[str] = []
    for step in best.get("steps", []):
        step_instructions.append(step.get("instruction", ""))
        pl = step.get("polyline", "")
        if pl:
            polyline_parts.append(pl)
    return {
        "origin": origin,
        "destination": destination,
        "distance_m": int(best.get("distance", 0)),
        "duration_s": int(best.get("duration", 0)),
        "tolls": float(best.get("tolls", 0)),
        "polyline": ";".join(polyline_parts),
        "steps": step_instructions,
    }


async def search_poi(
    keywords: str,
    location: str | None = None,
    city: str | None = None,
    types: str | None = None,
    radius: int = 5000,
) -> str:
    """POI 搜索。

    Args:
        keywords: 搜索关键词
        location: 中心点经纬度 "lng,lat"
        city: 城市名
        types: POI 类型
        radius: 搜索半径（米）
    """
    params = {
        "key": settings.AMAP_API_KEY,
        "keywords": keywords,
        "offset": 10,
        "output": "JSON",
    }
    if location:
        params["location"] = location
        params["radius"] = radius
    if city:
        params["city"] = city
    if types:
        params["types"] = types

    logger.info(
        "AMAP search_poi start | keywords=%s city=%s location=%s types=%s radius=%s key_configured=%s",
        keywords,
        city,
        location,
        types,
        radius,
        bool(settings.AMAP_API_KEY),
    )

    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(f"{AMAP_BASE}/place/text", params=params)
        data = resp.json()
    logger.info(
        "AMAP search_poi response | http=%s status=%s info=%s infocode=%s count=%s",
        resp.status_code,
        data.get("status"),
        data.get("info"),
        data.get("infocode"),
        data.get("count"),
    )
    if data.get("status") != "1":
        return (
            f"高德 POI 查询失败: info={data.get('info', 'unknown error')} "
            f"infocode={data.get('infocode', '-') }"
        )
    pois = data.get("pois", [])
    logger.info("AMAP search_poi parsed | poi_count=%s", len(pois))
    if not pois:
        return "未找到相关 POI"
    results = []
    for poi in pois[:8]:
        results.append(
            f"- {poi.get('name', '?')} ({poi.get('type', '?')}) "
            f"地址: {poi.get('address', '?')} "
            f"坐标: {poi.get('location', '?')}"
        )
    logger.info("AMAP search_poi success | returned=%s", min(len(pois), 8))
    return "\n".join(results)


async def search_poi_raw(
    keywords: str,
    location: str | None = None,
    city: str | None = None,
    types: str | None = None,
    radius: int = 5000,
    city_limit: bool = False,
) -> list[dict]:
    """POI 搜索 — 返回结构化数据列表。

    Each item: {name, type, address, location (str "lng,lat"), tel}
    Returns empty list on failure.
    """
    params = {
        "key": settings.AMAP_API_KEY,
        "keywords": keywords,
        "offset": 10,
        "output": "JSON",
    }
    if location:
        params["location"] = location
        params["radius"] = radius
    if city:
        params["city"] = city
        if city_limit:
            params["citylimit"] = "true"
    if types:
        params["types"] = types
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(f"{AMAP_BASE}/place/text", params=params)
        data = resp.json()
    if data.get("status") != "1":
        logger.warning("search_poi_raw failed: %s", data.get("info"))
        return []
    pois = data.get("pois", [])
    results: list[dict] = []
    for poi in pois[:10]:
        loc = poi.get("location", "")
        lat_lng = loc.split(",") if loc else []
        results.append({
            "name": poi.get("name", ""),
            "type": poi.get("type", ""),
            "address": poi.get("address", ""),
            "location": loc,
            "lat": lat_lng[1] if len(lat_lng) == 2 else "",
            "lng": lat_lng[0] if len(lat_lng) == 2 else "",
            "tel": poi.get("tel", ""),
            "province": poi.get("pname", ""),
            "city": poi.get("cityname", ""),
            "district": poi.get("adname", ""),
        })
    return results


async def geocode(address: str, city: str | None = None) -> str:
    """地址 → 经纬度。"""
    params = {"key": settings.AMAP_API_KEY, "address": address}
    if city:
        params["city"] = city
    logger.info(
        "AMAP geocode start | address=%s city=%s key_configured=%s",
        address,
        city,
        bool(settings.AMAP_API_KEY),
    )
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(f"{AMAP_BASE}/geocode/geo", params=params)
        data = resp.json()
    logger.info(
        "AMAP geocode response | http=%s status=%s info=%s infocode=%s count=%s",
        resp.status_code,
        data.get("status"),
        data.get("info"),
        data.get("infocode"),
        data.get("count"),
    )
    if data.get("status") != "1":
        return (
            f"高德地理编码失败: info={data.get('info', 'unknown error')} "
            f"infocode={data.get('infocode', '-') }"
        )
    geocodes = data.get("geocodes", [])
    logger.info("AMAP geocode parsed | geocode_count=%s", len(geocodes))
    if not geocodes:
        return f"未找到地址: {address}"
    g = geocodes[0]
    logger.info(
        "AMAP geocode success | formatted_address=%s location=%s",
        g.get("formatted_address", ""),
        g.get("location", ""),
    )
    return f"{g.get('formatted_address', '')} → {g.get('location', '')}"


async def geocode_raw(address: str, city: str | None = None) -> dict | None:
    """地址 → 经纬度 — 返回结构化数据。

    Returns dict: {formatted_address, location (str "lng,lat"), lat, lng, city, province}
    Returns None on failure.
    """
    params = {"key": settings.AMAP_API_KEY, "address": address}
    if city:
        params["city"] = city
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(f"{AMAP_BASE}/geocode/geo", params=params)
        data = resp.json()
    if data.get("status") != "1":
        return None
    geocodes = data.get("geocodes", [])
    if not geocodes:
        return None
    g = geocodes[0]
    loc = g.get("location", "")
    parts = loc.split(",") if loc else []
    return {
        "formatted_address": g.get("formatted_address", ""),
        "location": loc,
        "lng": parts[0] if len(parts) == 2 else "",
        "lat": parts[1] if len(parts) == 2 else "",
        "city": g.get("city", ""),
        "province": g.get("province", ""),
    }


# ── Anthropic Tool Schema（供 Agent 使用） ──

SEARCH_ROUTE_TOOL_SCHEMA = {
    "type": "object",
    "properties": {
        "origin": {"type": "string", "description": "起点，经纬度格式 lng,lat"},
        "destination": {"type": "string", "description": "终点，经纬度格式 lng,lat"},
        "strategy": {"type": "integer", "description": "路线策略: 0=最快 1=最短 2=避高速", "default": 0},
    },
    "required": ["origin", "destination"],
}

SEARCH_POI_TOOL_SCHEMA = {
    "type": "object",
    "properties": {
        "keywords": {"type": "string", "description": "搜索关键词"},
        "location": {"type": "string", "description": "中心点经纬度 lng,lat"},
        "city": {"type": "string", "description": "城市名"},
        "types": {"type": "string", "description": "POI类型"},
        "radius": {"type": "integer", "description": "搜索半径(米)", "default": 5000},
    },
    "required": ["keywords"],
}

GEOCODE_TOOL_SCHEMA = {
    "type": "object",
    "properties": {
        "address": {"type": "string", "description": "地址文本"},
        "city": {"type": "string", "description": "城市名（可选）"},
    },
    "required": ["address"],
}
