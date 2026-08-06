from __future__ import annotations

from decimal import Decimal

import pytest

from services.trip_service import (
    _geocode_fill,
    _location_city_hint,
    _route_polyline_fill,
)


@pytest.mark.asyncio
async def test_geocode_replaces_out_of_scope_same_name_result(monkeypatch) -> None:
    async def fake_search_poi_raw(
        keywords: str,
        location: str | None = None,
        city: str | None = None,
        types: str | None = None,
        radius: int = 5000,
        city_limit: bool = False,
    ) -> list[dict]:
        assert keywords == "北港村"
        assert city == "平潭"
        assert city_limit is True
        return [
            {
                "name": "北港村",
                "lat": "25.584804",
                "lng": "119.828741",
                "city": "福州市",
                "district": "平潭县",
            }
        ]

    async def fail_geocode_raw(address: str, city: str | None = None) -> None:
        raise AssertionError("精确 POI 已命中，不应进入地理编码回退")

    monkeypatch.setattr("tools.map_tool.search_poi_raw", fake_search_poi_raw)
    monkeypatch.setattr("tools.map_tool.geocode_raw", fail_geocode_raw)

    lat, lng = await _geocode_fill(
        "北港村",
        Decimal("39.558493"),
        Decimal("116.104402"),
        city="平潭",
        reference_lat=Decimal("25.498767"),
        reference_lng=Decimal("119.789893"),
        max_distance_km=250,
    )

    assert lat == Decimal("25.584804")
    assert lng == Decimal("119.828741")


@pytest.mark.asyncio
async def test_geocode_keeps_existing_coordinate_inside_trip_scope(monkeypatch) -> None:
    async def unexpected(*args, **kwargs):
        raise AssertionError("有效坐标不应再次调用高德")

    monkeypatch.setattr("tools.map_tool.search_poi_raw", unexpected)
    monkeypatch.setattr("tools.map_tool.geocode_raw", unexpected)

    lat, lng = await _geocode_fill(
        "北港村",
        Decimal("25.584804"),
        Decimal("119.828741"),
        city="平潭",
        reference_lat=Decimal("25.498767"),
        reference_lng=Decimal("119.789893"),
        max_distance_km=250,
    )

    assert lat == Decimal("25.584804")
    assert lng == Decimal("119.828741")


def test_city_hint_does_not_use_stay_description() -> None:
    assert _location_city_hint("北港村", "福州", "平潭") == "平潭"
    assert _location_city_hint("福州市区", "福州", "平潭") == "福州"
    assert _location_city_hint("福州", "福州", "平潭") == "福州"


@pytest.mark.asyncio
async def test_route_polyline_accepts_normal_local_road_detour(monkeypatch) -> None:
    async def fake_search_route_raw(*args, **kwargs) -> dict:
        return {"distance_m": 9900, "polyline": "119.87,25.54;119.83,25.58"}

    monkeypatch.setattr("tools.map_tool.search_route_raw", fake_search_route_raw)

    polyline = await _route_polyline_fill(
        Decimal("119.872246"),
        Decimal("25.543385"),
        Decimal("119.828741"),
        Decimal("25.584804"),
        None,
        expected_distance_km=6,
    )

    assert polyline == "119.87,25.54;119.83,25.58"


@pytest.mark.asyncio
async def test_route_polyline_rejects_cross_region_distance_mismatch(monkeypatch) -> None:
    async def fake_search_route_raw(*args, **kwargs) -> dict:
        return {"distance_m": 1_700_000, "polyline": "bad-cross-region-route"}

    monkeypatch.setattr("tools.map_tool.search_route_raw", fake_search_route_raw)

    polyline = await _route_polyline_fill(
        Decimal("119.872246"),
        Decimal("25.543385"),
        Decimal("116.104402"),
        Decimal("39.558493"),
        None,
        expected_distance_km=6,
    )

    assert polyline is None
