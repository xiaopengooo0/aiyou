"""爱游 — 天气查询工具。"""

from __future__ import annotations

import logging

import httpx

from app.config import settings

QWEATHER_BASE = "https://devapi.qweather.com/v7"
logger = logging.getLogger(__name__)


async def get_weather(
    location: str,
    lang: str = "zh",
) -> str:
    """获取天气预报。

    Args:
        location: 经纬度 "lng,lat" 或城市名
        lang: 语言
    """
    params = {
        "key": settings.QWEATHER_API_KEY,
        "location": location,
        "lang": lang,
    }
    logger.info(
        "QWeather get_weather start | location=%s lang=%s key_configured=%s",
        location,
        lang,
        bool(settings.QWEATHER_API_KEY),
    )
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(f"{QWEATHER_BASE}/weather/3d", params=params)
        data = resp.json()
    logger.info(
        "QWeather get_weather response | http=%s code=%s fxLink=%s",
        resp.status_code,
        data.get("code"),
        data.get("fxLink"),
    )
    if data.get("code") != "200":
        return f"和风天气查询失败: code={data.get('code')}"
    daily = data.get("daily", [])
    logger.info("QWeather get_weather parsed | daily_count=%s", len(daily))
    if not daily:
        return "暂无天气数据"
    results = []
    for day in daily[:3]:
        results.append(
            f"{day.get('fxDate', '?')}: "
            f"{day.get('textDay', '?')} → {day.get('textNight', '?')} "
            f"{day.get('tempMin', '?')}~{day.get('tempMax', '?')}°C "
            f"风力 {day.get('windScaleDay', '?')}级"
        )
    logger.info(
        "QWeather get_weather success | returned_days=%s first_day=%s",
        min(len(daily), 3),
        daily[0].get("fxDate") if daily else None,
    )
    return "\n".join(results)


GET_WEATHER_TOOL_SCHEMA = {
    "type": "object",
    "properties": {
        "location": {"type": "string", "description": "位置，经纬度 lng,lat"},
        "lang": {"type": "string", "description": "语言", "default": "zh"},
    },
    "required": ["location"],
}
