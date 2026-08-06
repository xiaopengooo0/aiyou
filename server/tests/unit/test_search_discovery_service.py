from __future__ import annotations

from services.search_discovery_service import (
    _format_unresponsive_engines,
    _is_open_web_result,
    _result_matches_platforms,
    map_platforms,
    normalize_collection_url,
)
from services.searxng_client import SearXNGResult


def test_format_unresponsive_engines_accepts_searxng_pairs() -> None:
    assert _format_unresponsive_engines(
        [["baidu", "CAPTCHA"], ["bing", "timeout"], ["baidu", "CAPTCHA"]]
    ) == ["baidu: CAPTCHA", "bing: timeout"]


def test_format_unresponsive_engines_accepts_legacy_shapes() -> None:
    assert _format_unresponsive_engines(
        ["baidu", {"engine": "bing", "reason": "timeout"}]
    ) == ["baidu", "bing: timeout"]


def test_generic_fallback_result_is_limited_to_requested_platforms() -> None:
    assert _result_matches_platforms(
        "https://www.bilibili.com/video/BV123", ["bilibili", "zhihu"]
    )
    assert not _result_matches_platforms(
        "https://example.com/travel", ["bilibili", "zhihu"]
    )


def test_normalize_collection_url_removes_fragment_and_trailing_slash() -> None:
    assert normalize_collection_url("HTTPS://Example.COM/path/?b=1#part") == "https://example.com/path?b=1"


def test_open_web_excludes_known_platforms_and_search_engines() -> None:
    assert _is_open_web_result(SearXNGResult(
        title="平潭攻略",
        url="https://www.sohu.com/a/123",
        content="",
    ))
    assert not _is_open_web_result(SearXNGResult(
        title="知乎攻略",
        url="https://zhuanlan.zhihu.com/p/123",
        content="",
    ))
    assert not _is_open_web_result(SearXNGResult(
        title="搜索结果",
        url="https://www.bing.com/search?q=test",
        content="",
    ))


def test_map_platforms_keeps_explicit_open_web_channel() -> None:
    assert map_platforms(["xhs", "bili", "open_web"]) == [
        "xiaohongshu",
        "bilibili",
        "open_web",
    ]
