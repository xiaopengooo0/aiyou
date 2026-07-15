"""爱游 — LLM 结构化提取用的 Pydantic Schema。

这些 Schema 直接转换为 Anthropic tool_use 的 input_schema，
每个 Field 的 description 就是给模型的提示词。
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class RoutePointExtraction(BaseModel):
    """路线途经点。"""
    name: str = Field(description="地点名称，如'稻城亚丁'")
    lat: float | None = Field(None, description="纬度（如有）")
    lng: float | None = Field(None, description="经度（如有）")
    order_hint: int | None = Field(None, description="在路线中的顺序，从 0 开始")


class TravelFactExtraction(BaseModel):
    """从搜索摘要或文章中提取的结构化旅行事实。"""

    # ── 核心字段 ──
    destination: str | None = Field(None, description="目的地名称")
    origin: str | None = Field(None, description="出发地名称")
    route_points: list[RoutePointExtraction] | None = Field(
        None, description="路线途经点列表，按出现顺序排列"
    )
    season: str | None = Field(
        None,
        description="最佳旅行季节: spring / summer / autumn / winter / all_year",
    )
    budget: str | None = Field(None, description="预算描述，如'人均3000-5000元'")
    total_days: int | None = Field(None, description="建议旅行天数")
    total_distance_km: int | None = Field(None, description="总距离（公里）")

    # ── 内容字段 ──
    highlights: list[str] | None = Field(
        None, description="亮点列表，3-5 个简短短语"
    )
    tips: list[str] | None = Field(
        None, description="实用建议，3-5 条简短短语"
    )
    parking_tips: list[str] | None = Field(
        None, description="停车相关建议（自驾游特有）"
    )
    drive_difficulty: str | None = Field(
        None,
        description="驾驶难度: easy(高速为主) / moderate(国道+山路) / hard(越野/高原) / extreme(无人区)",
    )
    road_conditions: str | None = Field(None, description="路况描述")

    # ── 元数据 ──
    confidence: float = Field(
        0.5,
        description="提取置信度 0-1：明确提及=0.9，推断=0.5，猜测=0.2",
    )
    source_snippet: str | None = Field(
        None, description="支持该提取的原文关键片段"
    )
