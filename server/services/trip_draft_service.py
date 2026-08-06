"""TripDraft 固定校验和确认提交工作流。"""

from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.db import AgentToolCall, ChatSession, TripDraft
from models.schemas import TripDraftConfirmOut, TripDraftOut
from services.trip_service import create_trip_from_plan


class TripDraftConflictError(ValueError):
    pass


def _normalize_location(value: Any) -> str:
    normalized = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff]", "", str(value or "")).lower()
    for token in ("平潭国际旅游岛", "国际旅游岛", "风景名胜区", "景区", "片区", "市区"):
        normalized = normalized.replace(token, "")
    return normalized


def _same_location(left: Any, right: Any) -> bool:
    left_name = _normalize_location(left)
    right_name = _normalize_location(right)
    if not left_name or not right_name:
        return False
    return left_name == right_name or (
        min(len(left_name), len(right_name)) >= 2
        and (left_name in right_name or right_name in left_name)
    )


def _is_no_stay(value: Any) -> bool:
    text = str(value or "")
    return any(token in text for token in ("返程", "返回", "无住宿", "不住宿", "当天往返"))


def validate_trip_draft(
    trip_input: dict[str, Any],
    plan_data: dict[str, Any],
    execution_evidence: dict[str, Any] | None = None,
) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    origin = str(trip_input.get("origin") or "").strip()
    destination = str(trip_input.get("destination") or "").strip()
    total_days = int(trip_input.get("total_days") or 0)
    days = list(plan_data.get("days") or [])
    daily_limit = int(trip_input.get("daily_route_limit") or 400)
    itinerary = list(trip_input.get("itinerary") or [])
    planning_basis = dict(trip_input.get("planning_basis") or {})

    if not origin:
        errors.append("缺少出发地")
    if not destination:
        errors.append("缺少目的地")
    if total_days <= 0:
        errors.append("行程天数必须大于 0")
    if total_days and len(days) != total_days:
        warnings.append(f"计划天数为 {total_days}，但生成了 {len(days)} 天安排")

    evidence_queries = [item for item in planning_basis.get("evidence_queries") or [] if str(item).strip()]
    candidate_pois = [item for item in planning_basis.get("candidate_pois") or [] if item]
    evidence_sources = [item for item in planning_basis.get("evidence_sources") or [] if item]
    limitations = [str(item) for item in planning_basis.get("limitations") or [] if str(item).strip()]
    minimum_candidates = max(4, min(8, total_days * 2))
    if len(evidence_queries) < 2:
        errors.append("攻略检索覆盖不足：至少需要 2 个不同角度的检索词")
    if len(candidate_pois) < minimum_candidates:
        errors.append(f"候选景点覆盖不足：至少需要比较 {minimum_candidates} 个 POI")
    if not evidence_sources and not any(
        token in limitation for limitation in limitations for token in ("未找到", "空", "不足", "不可用")
    ):
        errors.append("未记录数据采集内容来源；无召回结果时也必须在 limitations 中说明")

    if execution_evidence is not None:
        executed_queries = {
            str(item).strip()
            for item in execution_evidence.get("content_queries") or []
            if str(item).strip()
        }
        executed_source_urls = {
            str(item).strip()
            for item in execution_evidence.get("content_source_urls") or []
            if str(item).strip()
        }
        declared_source_urls = {
            str(item.get("url") or "").strip()
            for item in evidence_sources
            if isinstance(item, dict) and str(item.get("url") or "").strip()
        }
        segment_count = sum(
            len(item.get("drive_segments") or [])
            for item in itinerary
        )
        if len(executed_queries) < 2:
            errors.append("本次 Agent 执行的采集内容检索少于 2 次")
        if not set(evidence_queries).issubset(executed_queries):
            errors.append("planning_basis 中存在本次 Agent 未实际执行的攻略检索词")
        if int(execution_evidence.get("poi_search_count") or 0) < (3 if total_days >= 2 else 1):
            errors.append("本次 Agent 的全域/分区 POI 检索不足")
        if int(execution_evidence.get("route_check_count") or 0) < segment_count:
            errors.append(
                f"真实路线校验不足：{segment_count} 个路段仅执行了 "
                f"{int(execution_evidence.get('route_check_count') or 0)} 次路线查询"
            )
        undeclared = declared_source_urls - executed_source_urls
        if undeclared:
            errors.append("规划依据包含未由本次采集检索返回的内容来源")

    previous_day_destination: str | None = None
    for item in itinerary:
        day_index = int(item.get("day") or 0)
        segments = list(item.get("drive_segments") or [])
        if not segments:
            errors.append(f"第 {day_index or '?'} 天缺少可执行的驾车路段")
            continue

        first_origin = str(segments[0].get("origin") or "")
        if previous_day_destination and not _same_location(previous_day_destination, first_origin):
            errors.append(
                f"第 {day_index or '?'} 天起点“{first_origin}”与前一天终点“{previous_day_destination}”不连续"
            )

        endpoints: list[str] = []
        for index, segment in enumerate(segments, start=1):
            segment_origin = str(segment.get("origin") or "").strip()
            segment_destination = str(segment.get("destination") or "").strip()
            endpoints.extend((segment_origin, segment_destination))
            if not segment_origin or not segment_destination:
                errors.append(f"第 {day_index or '?'} 天第 {index} 段缺少起点或终点")
            if int(segment.get("distance") or 0) <= 0:
                errors.append(f"第 {day_index or '?'} 天第 {index} 段缺少真实路线距离")
            if int(segment.get("duration") or 0) <= 0:
                errors.append(f"第 {day_index or '?'} 天第 {index} 段缺少真实路线时间")
            if index > 1:
                prior_destination = str(segments[index - 2].get("destination") or "")
                if not _same_location(prior_destination, segment_origin):
                    errors.append(
                        f"第 {day_index or '?'} 天第 {index} 段起点“{segment_origin}”与上一段终点“{prior_destination}”不连续"
                    )

            for scenic_spot in segment.get("scenic_spots") or []:
                scenic_name = str(scenic_spot or "")
                if any(token in scenic_name for token in ("沿途", "途经", "路过")):
                    continue
                if not any(_same_location(scenic_name, endpoint) for endpoint in endpoints):
                    errors.append(
                        f"第 {day_index or '?'} 天景点“{scenic_name}”只出现在介绍中，必须拆为实际停靠路段"
                    )

        last_destination = str(segments[-1].get("destination") or "")
        accommodation = (item.get("accommodation") or {}).get("location")
        if accommodation and not _is_no_stay(accommodation) and not _same_location(
            last_destination, accommodation,
        ):
            errors.append(
                f"第 {day_index or '?'} 天终点“{last_destination}”未抵达住宿地“{accommodation}”"
            )
        previous_day_destination = last_destination

    for day in days:
        day_index = int(day.get("day_index") or 0)
        distance = sum(
            int(segment.get("distance_km") or 0)
            for segment in day.get("segments") or []
        )
        if distance > daily_limit:
            errors.append(f"第 {day_index or '?'} 天里程 {distance}km 超过上限 {daily_limit}km")

    result = {
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "validator_version": "2",
    }
    if execution_evidence is not None:
        result["execution_evidence"] = execution_evidence
    return result


async def get_planner_execution_evidence(
    run_id: uuid.UUID,
    db: AsyncSession,
) -> dict[str, Any]:
    """从真实 AgentToolCall 记录构建不可由模型自行伪造的规划执行证据。"""
    result = await db.execute(
        select(AgentToolCall)
        .where(AgentToolCall.run_id == run_id, AgentToolCall.status == "completed")
        .order_by(AgentToolCall.started_at.asc())
    )
    calls = list(result.scalars().all())
    content_queries: list[str] = []
    content_source_urls: list[str] = []
    poi_search_count = 0
    route_check_count = 0
    for call in calls:
        if call.tool_name == "search_content_evidence":
            query = str((call.input_data or {}).get("query") or "").strip()
            if query and query not in content_queries:
                content_queries.append(query)
            try:
                payload = json.loads(call.output_text or "{}")
            except (TypeError, json.JSONDecodeError):
                payload = {}
            for item in payload.get("evidence_items") or []:
                url = str(item.get("url") or "").strip() if isinstance(item, dict) else ""
                if url and url not in content_source_urls:
                    content_source_urls.append(url)
        elif call.tool_name == "search_poi":
            poi_search_count += 1
        elif call.tool_name == "get_route":
            route_check_count += 1
    return {
        "content_queries": content_queries,
        "content_source_urls": content_source_urls,
        "poi_search_count": poi_search_count,
        "route_check_count": route_check_count,
    }


async def create_trip_draft(
    user_id: uuid.UUID,
    session_id: uuid.UUID,
    trip_input: dict[str, Any],
    plan_data: dict[str, Any],
    db: AsyncSession,
    execution_evidence: dict[str, Any] | None = None,
) -> TripDraftOut:
    validation = validate_trip_draft(
        trip_input,
        plan_data,
        execution_evidence=execution_evidence,
    )
    draft = TripDraft(
        user_id=user_id,
        session_id=session_id,
        trip_input=trip_input,
        plan_data=plan_data,
        validation=validation,
    )
    db.add(draft)
    await db.commit()
    await db.refresh(draft)
    return TripDraftOut.model_validate(draft)


async def confirm_trip_draft(
    draft_id: uuid.UUID,
    user_id: uuid.UUID,
    db: AsyncSession,
) -> TripDraftConfirmOut | None:
    result = await db.execute(
        select(TripDraft)
        .where(TripDraft.id == draft_id, TripDraft.user_id == user_id)
        .with_for_update()
    )
    draft = result.scalar_one_or_none()
    if draft is None:
        return None
    if draft.status == "confirmed" and draft.confirmed_trip_id is not None:
        return TripDraftConfirmOut(draft_id=draft.id, trip_id=draft.confirmed_trip_id)
    if draft.status != "pending":
        raise TripDraftConflictError("当前草稿状态不允许确认")
    if not bool((draft.validation or {}).get("valid")):
        raise TripDraftConflictError("草稿校验未通过，不能创建正式行程")

    trip = await create_trip_from_plan(
        user_id=user_id,
        plan_data=draft.plan_data,
        db=db,
        commit=False,
    )
    draft.status = "confirmed"
    draft.confirmed_trip_id = trip.id
    draft.confirmed_at = datetime.now(timezone.utc)
    session = await db.get(ChatSession, draft.session_id)
    if session is not None and session.user_id == user_id:
        session.trip_id = trip.id
    await db.commit()
    return TripDraftConfirmOut(draft_id=draft.id, trip_id=trip.id)
