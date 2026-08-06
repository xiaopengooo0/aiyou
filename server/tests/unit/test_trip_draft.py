from __future__ import annotations

from services.trip_draft_service import validate_trip_draft


def test_valid_trip_draft_passes_fixed_validator() -> None:
    validation = validate_trip_draft(
        {
            "origin": "成都",
            "destination": "康定",
            "total_days": 1,
            "daily_route_limit": 400,
            "planning_basis": {
                "evidence_queries": ["康定自驾攻略", "康定避坑小众景点"],
                "candidate_pois": [
                    {"name": "折多山"}, {"name": "新都桥"},
                    {"name": "木格措"}, {"name": "塔公草原"},
                ],
                "evidence_sources": [{
                    "title": "康定自驾攻略",
                    "url": "https://example.com/kangding",
                    "used_for": "候选景点",
                }],
                "limitations": [],
            },
            "itinerary": [{
                "day": 1,
                "accommodation": {"location": "康定"},
                "drive_segments": [{
                    "origin": "成都",
                    "destination": "康定",
                    "distance": 280,
                    "duration": 240,
                    "scenic_spots": [],
                }],
            }],
        },
        {
            "days": [{
                "day_index": 1,
                "segments": [{"distance_km": 280}],
            }],
        },
    )

    assert validation["valid"] is True
    assert validation["errors"] == []


def test_trip_draft_rejects_missing_locations_and_excess_distance() -> None:
    validation = validate_trip_draft(
        {"origin": "", "destination": "", "total_days": 1, "daily_route_limit": 300},
        {"days": [{"day_index": 1, "segments": [{"distance_km": 450}]}]},
    )

    assert validation["valid"] is False
    assert "缺少出发地" in validation["errors"]
    assert any("超过上限" in item for item in validation["errors"])


def test_trip_draft_rejects_hidden_stop_and_discontinuous_route() -> None:
    validation = validate_trip_draft(
        {
            "origin": "福州",
            "destination": "平潭",
            "total_days": 2,
            "daily_route_limit": 400,
            "planning_basis": {
                "evidence_queries": ["平潭三日自驾攻略", "平潭南线避坑"],
                "candidate_pois": [
                    {"name": name} for name in (
                        "象鼻湾", "将军山", "海坛古城", "坛南湾",
                    )
                ],
                "limitations": [],
            },
            "itinerary": [
                {
                    "day": 1,
                    "accommodation": {"location": "坛南湾"},
                    "drive_segments": [{
                        "origin": "福州",
                        "destination": "坛南湾",
                        "distance": 103,
                        "duration": 96,
                        "scenic_spots": ["海坛古城"],
                    }],
                },
                {
                    "day": 2,
                    "accommodation": {"location": "北港村"},
                    "drive_segments": [{
                        "origin": "仙人井",
                        "destination": "长江澳",
                        "distance": 20,
                        "duration": 30,
                        "scenic_spots": [],
                    }],
                },
            ],
        },
        {
            "days": [
                {"day_index": 1, "segments": [{"distance_km": 103}]},
                {"day_index": 2, "segments": [{"distance_km": 20}]},
            ],
        },
    )

    assert validation["valid"] is False
    assert any("海坛古城" in item and "实际停靠" in item for item in validation["errors"])
    assert any("与前一天终点" in item for item in validation["errors"])
    assert any("未抵达住宿地" in item for item in validation["errors"])


def test_trip_draft_checks_actual_agent_tool_execution() -> None:
    trip_input = {
        "origin": "福州",
        "destination": "平潭",
        "total_days": 1,
        "daily_route_limit": 400,
        "planning_basis": {
            "evidence_queries": ["平潭自驾攻略", "平潭避坑"],
            "evidence_sources": [{
                "title": "采集攻略",
                "url": "https://example.com/claimed",
                "used_for": "景点候选",
            }],
            "candidate_pois": [
                {"name": "象鼻湾"}, {"name": "将军山"},
                {"name": "海坛古城"}, {"name": "坛南湾"},
            ],
            "limitations": [],
        },
        "itinerary": [{
            "day": 1,
            "accommodation": {"location": "坛南湾"},
            "drive_segments": [
                {"origin": "福州", "destination": "象鼻湾", "distance": 103, "duration": 97},
                {"origin": "象鼻湾", "destination": "坛南湾", "distance": 20, "duration": 40},
            ],
        }],
    }
    plan_data = {
        "days": [{
            "day_index": 1,
            "segments": [{"distance_km": 103}, {"distance_km": 20}],
        }],
    }

    validation = validate_trip_draft(
        trip_input,
        plan_data,
        execution_evidence={
            "content_queries": ["平潭自驾攻略"],
            "content_source_urls": ["https://example.com/actual"],
            "poi_search_count": 0,
            "route_check_count": 1,
        },
    )

    assert validation["valid"] is False
    assert any("少于 2 次" in item for item in validation["errors"])
    assert any("未实际执行" in item for item in validation["errors"])
    assert any("POI 检索不足" in item for item in validation["errors"])
    assert any("真实路线校验不足" in item for item in validation["errors"])
    assert any("未由本次采集检索返回" in item for item in validation["errors"])
