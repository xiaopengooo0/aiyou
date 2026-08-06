from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from threading import Lock
import time

from services.search_backends.mediacrawler_backend import MediaCrawlerBackend


def test_shared_backend_serializes_complete_platform_crawls(monkeypatch) -> None:
    backend = MediaCrawlerBackend()
    events: list[str] = []
    event_lock = Lock()

    def record(value: str) -> None:
        with event_lock:
            events.append(value)

    monkeypatch.setattr(backend, "_health_check", lambda: None)

    def fake_start(*, platform: str, keywords: str, cookies: str) -> None:
        record(f"start:{platform}")

    def fake_wait() -> None:
        time.sleep(0.02)
        record("wait")

    def fake_fetch(platform: str, **kwargs):
        record(f"fetch:{platform}")
        return []

    monkeypatch.setattr(backend, "_start_crawl", fake_start)
    monkeypatch.setattr(backend, "_wait_for_completion", fake_wait)
    monkeypatch.setattr(backend, "_fetch_results", fake_fetch)

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda platform: backend.search_platform(platform, "青岛"), ["xhs", "zhihu"]))

    starts = [index for index, value in enumerate(events) if value.startswith("start:")]
    assert len(starts) == 2
    first_platform = events[starts[0]].split(":", 1)[1]
    assert f"fetch:{first_platform}" in events[starts[0] + 1:starts[1]]
