from __future__ import annotations

from services.search_collectors.bili_search_collector import _parse_bing_html as parse_bili
from services.search_collectors.xiaohongshu_search_collector import (
    _parse_bing_html as parse_xhs,
)
from services.search_backends.mediacrawler_backend import MediaCrawlerCollector
from services.search_result_mapper import StructuredSearchResult


def _bing_result(url: str, title: str) -> str:
    return (
        '<li class="b_algo"><h2><a href="'
        + url
        + '">'
        + title
        + '</a></h2><div class="b_caption"><p>摘要</p></div></li>'
    )


def test_xhs_bing_parser_never_mislabels_open_web_result() -> None:
    html = _bing_result("https://www.sohu.com/a/1", "普通网页") + _bing_result(
        "https://www.xiaohongshu.com/explore/65abc123",
        "小红书笔记",
    )

    results = parse_xhs(html, 10)

    assert [item.url for item in results] == [
        "https://www.xiaohongshu.com/explore/65abc123"
    ]
    assert results[0].source_type_hint == "xhs"


def test_bili_bing_parser_never_mislabels_open_web_result() -> None:
    html = _bing_result("https://zhuanlan.zhihu.com/p/1", "知乎文章") + _bing_result(
        "https://www.bilibili.com/video/BV1abc123",
        "B站视频",
    )

    results = parse_bili(html, 10)

    assert [item.url for item in results] == [
        "https://www.bilibili.com/video/BV1abc123"
    ]
    assert results[0].source_type_hint == "bilibili"


def test_mediacrawler_fallback_exposes_degraded_diagnostics() -> None:
    class UnavailableBackend:
        def is_available(self) -> bool:
            return False

    class FakeBingBackend:
        pass

    class FallbackCollector:
        _backend = FakeBingBackend()

        def search(self, query: str, *, max_results: int):
            return [StructuredSearchResult(
                url="https://example.com/result",
                title=query,
            )]

    collector = MediaCrawlerCollector(
        "xiaohongshu",
        UnavailableBackend(),  # type: ignore[arg-type]
        fallback=FallbackCollector(),
    )

    assert collector.search("平潭", max_results=1)
    assert collector.last_degraded is True
    assert collector.last_backend == "FakeBingBackend"
    assert "未启动" in (collector.last_warning or "")
