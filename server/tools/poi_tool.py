"""爱游 — POI 搜索工具（高德封装）。"""

from __future__ import annotations

from tools.map_tool import search_poi, SEARCH_POI_TOOL_SCHEMA

# POI 类型映射（高德类型码）
POI_TYPE_MAP = {
    "gas_station": "加油站",
    "charging": "充电桩",
    "restaurant": "餐饮",
    "attraction": "风景名胜",
    "service_area": "服务区",
    "restroom": "公共厕所",
}

__all__ = ["search_poi", "SEARCH_POI_TOOL_SCHEMA", "POI_TYPE_MAP"]
