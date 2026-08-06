from models.extraction_schemas import RoutePointExtraction, TravelFactExtraction
from services.content_fact_service import _fact_items


def test_extraction_is_flattened_into_reviewable_atomic_facts() -> None:
    extraction = TravelFactExtraction(
        destination="稻城亚丁",
        total_days=5,
        route_points=[RoutePointExtraction(name="康定", order_hint=0)],
        highlights=["雪山草甸"],
        confidence=0.9,
    )

    facts = _fact_items(extraction)

    assert ("destination", "稻城亚丁") in facts
    assert ("total_days", 5) in facts
    assert any(predicate == "route_point" and value["name"] == "康定" for predicate, value in facts)
    assert ("highlight", "雪山草甸") in facts
