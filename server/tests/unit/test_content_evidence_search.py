from __future__ import annotations

from tools.content_evidence_tool import _extract_search_terms


def test_extract_search_terms_keeps_destination_from_natural_query() -> None:
    terms = _extract_search_terms("平潭岛自驾游三天两晚攻略", destination="平潭")

    assert "平潭" in terms
    assert "平潭岛" in terms
    assert "攻略" not in terms


def test_extract_search_terms_handles_province_destination_phrase() -> None:
    terms = _extract_search_terms("福建平潭小众景点避坑")

    assert "平潭" in terms
