"""爱游 — 搜索发现编排服务。

编排 SearXNG 搜索 → LLM 结构化提取 → 入库 的完整流程。
复用现有 content_collection_service / collection_task_service。
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.db import CollectionTask, CollectionTaskEvent, CollectionTaskItem
from models.enums import ContentFreshness, ContentSourceStatus
from models.schemas import ContentSourceCreate
from services.collection_task_service import create_task, update_task
from services.content_collection_service import (
    collect_content_source,
    get_content_source_by_url,
)
from services.llm_extraction_service import ExtractionError, LLMExtractionService
from services.content_fact_service import persist_extraction_facts
from services.multi_channel_search_service import MultiChannelSearchService
from services.search_result_mapper import StructuredSearchResult, normalize_source_type
from services.searxng_client import (
    PLATFORM_SITE_FILTERS,
    SearXNGAsyncClient,
    SearXNGResult,
    infer_platform,
    infer_source_type,
)

logger = logging.getLogger(__name__)

# 前端平台简称 → 后端 PLATFORM_SITE_FILTERS 键
FRONTEND_PLATFORM_MAP: dict[str, str] = {
    "xhs": "xiaohongshu",
    "zhihu": "zhihu",
    "bili": "bilibili",
    "dy": "douyin",
    "wb": "weibo",
    "ks": "douyin",
    "tieba": "ctrip",
    "open_web": "open_web",
}

OPEN_WEB_PLATFORM = "open_web"
DEFAULT_DISCOVERY_PLATFORMS = [*PLATFORM_SITE_FILTERS.keys(), OPEN_WEB_PLATFORM]
_BLOCKED_OPEN_WEB_HOSTS = {
    "bing.com",
    "www.bing.com",
    "baidu.com",
    "www.baidu.com",
    "google.com",
    "www.google.com",
    "sogou.com",
    "www.sogou.com",
}


@dataclass
class DiscoveryCandidate:
    """A normalized candidate with provenance retained through persistence."""

    platform: str
    backend: str
    result: StructuredSearchResult


def _structured_from_searxng(item: SearXNGResult) -> StructuredSearchResult:
    return StructuredSearchResult(
        url=item.url,
        title=item.title or item.url,
        source_type_hint=infer_source_type(item.url),
        summary=item.content[:500] if item.content else None,
        language="zh-CN",
        extra_metadata={
            "search_score": item.score,
            "search_engines": item.engines,
            "search_engine": item.engine,
            "thumbnail": item.thumbnail or None,
            "published_date_raw": item.published_date,
        },
    )


def _candidate_text(candidate: DiscoveryCandidate) -> str:
    result = candidate.result
    if result.article and result.article.body_text:
        return result.article.body_text
    return result.summary or result.title


def _is_open_web_result(item: SearXNGResult) -> bool:
    """Keep public web results separate from platform-native channels."""
    parsed = urlsplit(item.url.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return False
    host = parsed.netloc.lower().split(":", 1)[0]
    if host in _BLOCKED_OPEN_WEB_HOSTS or infer_platform(item.url) is not None:
        return False
    return bool(item.title.strip())


def _format_unresponsive_engines(items: list[Any]) -> list[str]:
    """Normalize SearXNG's mixed engine failure payload for logs/UI."""
    normalized: list[str] = []
    for item in items:
        if isinstance(item, (list, tuple)):
            engine = str(item[0]).strip() if item else "unknown"
            reason = str(item[1]).strip() if len(item) > 1 else ""
            label = f"{engine}: {reason}" if reason else engine
        elif isinstance(item, dict):
            engine = str(item.get("engine") or item.get("name") or "unknown").strip()
            reason = str(item.get("reason") or item.get("error") or "").strip()
            label = f"{engine}: {reason}" if reason else engine
        else:
            label = str(item).strip()
        if label and label not in normalized:
            normalized.append(label)
    return normalized


def _result_matches_platforms(url: str, platforms: list[str]) -> bool:
    """Return whether a generic fallback result belongs to a requested site."""
    requested_domains = []
    for platform in platforms:
        site_filter = PLATFORM_SITE_FILTERS.get(platform, "")
        requested_domains.extend(
            token.removeprefix("site:").strip()
            for token in site_filter.split(" OR ")
            if token.strip().startswith("site:")
        )
    return any(domain and domain in url for domain in requested_domains)


def normalize_collection_url(url: str) -> str:
    """Create a stable URL key for task-item deduplication."""
    parsed = urlsplit(url.strip())
    path = parsed.path.rstrip("/") or "/"
    return urlunsplit((parsed.scheme.lower(), parsed.netloc.lower(), path, parsed.query, ""))


def map_platforms(platforms: list[str] | None) -> list[str] | None:
    """将前端平台键映射为后端 SearXNG 平台键，去重。"""
    if platforms is None:
        return None
    mapped = {FRONTEND_PLATFORM_MAP.get(p, p) for p in platforms}
    return [p for p in DEFAULT_DISCOVERY_PLATFORMS if p in mapped]


class SearchDiscoveryService:
    """搜索发现服务 — 编排 SearXNG + LLM + 入库。"""

    def __init__(
        self,
        searxng_url: str = "http://localhost:8081",
        mediacrawler_url: str = "http://127.0.0.1:8080",
        mediacrawler_login_type: str = "cookie",
        mediacrawler_headless: bool = True,
    ) -> None:
        self.searxng = SearXNGAsyncClient(base_url=searxng_url)
        self.multi_channel = MultiChannelSearchService(
            mediacrawler_url=mediacrawler_url,
            mediacrawler_login_type=mediacrawler_login_type,
            mediacrawler_headless=mediacrawler_headless,
        )
        self.llm = LLMExtractionService()

    async def discover_and_collect(
        self,
        query: str,
        platforms: list[str] | None = None,
        time_range: str | None = None,
        max_results_per_platform: int = 20,
        extract_facts: bool = True,
        db: AsyncSession | None = None,
        owner_id: uuid.UUID | None = None,
        task_id: uuid.UUID | None = None,
    ) -> dict[str, Any]:
        """执行搜索发现 + 提取 + 入库。

        Args:
            query: 搜索关键词，如 "川西自驾攻略"。
            platforms: 目标平台列表（后端键名），默认全部。
            time_range: 时间过滤 day/week/month/year。
            max_results_per_platform: 每个平台最大结果数。
            extract_facts: 是否执行 LLM 结构化提取。
            db: 数据库会话。

        Returns:
            {"sources_created": int, "facts_extracted": int, "errors": int}
        """
        stats: dict[str, Any] = {
            "sources_created": 0,
            "facts_extracted": 0,
            "errors": 0,
            "items_total": 0,
            "items_succeeded": 0,
            "items_failed": 0,
            "items_degraded": 0,
            "platform_stats": {},
        }
        all_candidates: list[DiscoveryCandidate] = []

        try:
            # ── Step 1: 混合通道搜索 ──
            # Platform-native collectors are preferred for XHS/Zhihu/Bilibili.
            # SearXNG is only used as their fallback, as the primary backend for
            # platforms without a native collector, and for the explicit
            # ``open_web`` channel.
            target_platforms = list(dict.fromkeys(platforms or DEFAULT_DISCOVERY_PLATFORMS))
            registered = set(self.multi_channel.registered_platforms())
            native_platforms = [p for p in target_platforms if p in registered]
            searxng_platforms = [
                p for p in target_platforms
                if p in PLATFORM_SITE_FILTERS and p not in registered
            ]
            unresponsive: list[Any] = []
            platform_stats: dict[str, dict[str, Any]] = {
                platform: {
                    "backend": "pending",
                    "matched": 0,
                    "accepted": 0,
                    "filtered": 0,
                    "degraded": False,
                    "error": None,
                }
                for platform in target_platforms
            }
            stats["platform_stats"] = platform_stats
            generic_results: list[SearXNGResult] = []

            if task_id is not None and db is not None:
                for platform in target_platforms:
                    db.add(CollectionTaskEvent(
                        task_id=task_id,
                        event_type="platform.search_started",
                        stage="discovering",
                        payload={"platform": platform},
                    ))
                await db.commit()

            async def _search_searxng(platform: str):
                try:
                    if platform == OPEN_WEB_PLATFORM:
                        resp = await self.searxng.search(query=query, time_range=time_range)
                    else:
                        resp = await self.searxng.search_platform(platform, query, time_range)
                    unresponsive.extend(resp.unresponsive_engines)
                    results = resp.results
                    if platform == OPEN_WEB_PLATFORM:
                        generic_results.extend(results)
                        results = [item for item in results if _is_open_web_result(item)]
                    else:
                        results = [
                            item for item in results
                            if _result_matches_platforms(item.url, [platform])
                        ]
                    return platform, results[:max_results_per_platform], resp.unresponsive_engines, None
                except Exception as e:
                    logger.error("搜索失败 [%s]: %s", platform, e)
                    return platform, [], [], f"{type(e).__name__}: {e}"

            native_task = asyncio.create_task(
                self.multi_channel.asearch(
                    query,
                    platforms=native_platforms,
                    max_per_platform=max_results_per_platform,
                )
            ) if native_platforms else None
            primary_searxng = await asyncio.gather(
                *[
                    _search_searxng(platform)
                    for platform in target_platforms
                    if platform in searxng_platforms or platform == OPEN_WEB_PLATFORM
                ]
            )
            native_result = await native_task if native_task is not None else None

            empty_native: list[str] = []
            if native_result is not None:
                for channel in native_result.platforms:
                    channel_stats = platform_stats[channel.platform]
                    channel_stats.update({
                        "backend": channel.backend,
                        "matched": len(channel.results),
                        "degraded": channel.degraded,
                        "error": channel.error or channel.warning,
                    })
                    for item in channel.results:
                        all_candidates.append(DiscoveryCandidate(
                            platform=channel.platform,
                            backend=channel.backend,
                            result=item,
                        ))
                    if not channel.results:
                        empty_native.append(channel.platform)

            # Native channel returned nothing: make one SearXNG site-filtered
            # fallback call. This is sequential by design, so the same platform
            # is never searched twice concurrently.
            native_fallbacks = await asyncio.gather(
                *[_search_searxng(platform) for platform in empty_native]
            )
            for platform, results, engine_failures, error in [
                *primary_searxng,
                *native_fallbacks,
            ]:
                channel_stats = platform_stats[platform]
                previous_backend = channel_stats["backend"]
                is_native_fallback = platform in empty_native
                channel_stats["backend"] = (
                    f"{previous_backend}->searxng"
                    if is_native_fallback and previous_backend != "pending"
                    else "searxng"
                )
                channel_stats["matched"] = len(results)
                channel_stats["degraded"] = bool(
                    channel_stats["degraded"] or is_native_fallback or engine_failures or error
                )
                fallback_error = error
                if not fallback_error and engine_failures:
                    failures = _format_unresponsive_engines(engine_failures)
                    fallback_error = f"部分搜索引擎不可用: {', '.join(failures)}"
                if fallback_error:
                    previous_error = channel_stats.get("error")
                    channel_stats["error"] = (
                        f"{previous_error}；{fallback_error}"
                        if previous_error and fallback_error not in previous_error
                        else fallback_error
                    )
                for item in results:
                    all_candidates.append(DiscoveryCandidate(
                        platform=platform,
                        backend="searxng",
                        result=_structured_from_searxng(item),
                    ))

            # A generic query often contains platform URLs even when the same
            # engine ignores or mishandles ``site:``. Re-route those already
            # fetched results only into channels that are still empty.
            generic_by_platform: dict[str, list[SearXNGResult]] = {}
            for item in generic_results:
                inferred = infer_platform(item.url)
                if inferred in platform_stats and inferred != OPEN_WEB_PLATFORM:
                    generic_by_platform.setdefault(inferred, []).append(item)
            for platform, results in generic_by_platform.items():
                channel_stats = platform_stats[platform]
                if channel_stats["matched"] or not results:
                    continue
                recovered = results[:max_results_per_platform]
                previous_backend = channel_stats["backend"]
                channel_stats["backend"] = f"{previous_backend}->searxng_generic"
                channel_stats["matched"] = len(recovered)
                channel_stats["degraded"] = True
                for item in recovered:
                    all_candidates.append(DiscoveryCandidate(
                        platform=platform,
                        backend="searxng_generic",
                        result=_structured_from_searxng(item),
                    ))

            # URL 去重
            seen_urls: set[str] = set()
            unique_results: list[DiscoveryCandidate] = []
            for candidate in all_candidates:
                normalized_url = normalize_collection_url(candidate.result.url)
                if normalized_url not in seen_urls:
                    seen_urls.add(normalized_url)
                    unique_results.append(candidate)
                    platform_stats[candidate.platform]["accepted"] += 1
                else:
                    platform_stats[candidate.platform]["filtered"] += 1

            logger.info(
                "搜索完成: query=%s, 去重前=%d, 去重后=%d",
                query,
                len(all_candidates),
                len(unique_results),
            )

            if task_id is not None and db is not None:
                for platform, channel_stats in platform_stats.items():
                    if (
                        channel_stats["error"]
                        and channel_stats["matched"] == 0
                        and channel_stats["backend"] == "searxng"
                    ):
                        event_type = "platform.search_failed"
                    elif channel_stats["degraded"]:
                        event_type = "platform.search_degraded"
                    else:
                        event_type = "platform.search_completed"
                    db.add(CollectionTaskEvent(
                        task_id=task_id,
                        event_type=event_type,
                        stage="discovering",
                        payload={"platform": platform, **channel_stats},
                    ))
                await db.commit()

            stats["platforms_degraded"] = sum(
                1 for item in platform_stats.values() if item["degraded"]
            )
            stats["platforms_failed"] = sum(
                1
                for item in platform_stats.values()
                if item["error"] and item["matched"] == 0 and item["backend"] == "searxng"
            )

            if not unique_results and unresponsive:
                engine_errors = _format_unresponsive_engines(unresponsive)
                logger.warning(
                    "搜索引擎无响应或无结果: %s", ", ".join(engine_errors)
                )
                stats["warning"] = (
                    f"搜索引擎无响应 ({', '.join(engine_errors)})，"
                    "请检查网络或引擎配置"
                )

            # Persist URL-level work units so the management console can show
            # real progress and diagnose an individual source.
            item_by_url: dict[str, CollectionTaskItem] = {}
            if task_id is not None and db is not None:
                existing_items = (await db.execute(
                    select(CollectionTaskItem).where(CollectionTaskItem.task_id == task_id)
                )).scalars().all()
                item_by_url = {item.normalized_url: item for item in existing_items}
                for candidate in unique_results:
                    result = candidate.result
                    normalized_url = normalize_collection_url(result.url)
                    if normalized_url not in item_by_url:
                        item = CollectionTaskItem(
                            task_id=task_id,
                            source_url=result.url,
                            normalized_url=normalized_url,
                            platform=candidate.platform,
                            stage="queued",
                            status="pending",
                        )
                        db.add(item)
                        item_by_url[normalized_url] = item
                task = await db.get(CollectionTask, task_id)
                if task is not None:
                    task.stage = "collecting"
                    task.progress = max(task.progress, 15)
                    task.total_count = len(unique_results)
                    db.add(CollectionTaskEvent(
                        task_id=task_id,
                        event_type="task.items_discovered",
                        stage=task.stage,
                        payload={"item_count": len(unique_results)},
                    ))
                await db.commit()
            stats["items_total"] = len(unique_results)

            # ── Step 2: 批量入库 ContentSource ──
            sources: list[tuple[str, DiscoveryCandidate]] = []
            for index, candidate in enumerate(unique_results):
                r = candidate.result
                item = item_by_url.get(normalize_collection_url(r.url))
                if item is not None:
                    item.status = "running"
                    item.stage = "collecting"
                    item.attempt_count += 1
                    item.started_at = datetime.now(timezone.utc)
                source_type = normalize_source_type(r.source_type_hint)
                source_metadata = dict(r.extra_metadata or {})
                source_metadata.update({
                    "discovery_query": query,
                    "discovery_method": "hybrid_search",
                    "discovery_backend": candidate.backend,
                    "platform": candidate.platform,
                })

                source_body = ContentSourceCreate(
                    url=r.url,
                    title=r.title,
                    source_type=source_type,
                    status=ContentSourceStatus.ACTIVE,
                    freshness=ContentFreshness.FRESH,
                    author=r.author,
                    published_at=r.published_at,
                    summary=r.summary[:500] if r.summary else None,
                    language=r.language or "zh-CN",
                    extra_metadata=source_metadata,
                )
                try:
                    source_out = await collect_content_source(source_body, db)
                    sources.append((r.url, candidate))
                    stats["sources_created"] += 1
                    stats["items_succeeded"] += 1
                    if item is not None:
                        item.status = "completed"
                        item.stage = "collected"
                        item.content_source_id = source_out.id
                        item.completed_at = datetime.now(timezone.utc)
                        item.result_metadata = {
                            "title": r.title,
                            "backend": candidate.backend,
                            "platform": candidate.platform,
                            "score": source_metadata.get("search_score"),
                        }
                except Exception as e:
                    logger.error("入库失败 [%s]: %s", r.url, e)
                    stats["errors"] += 1
                    stats["items_failed"] += 1
                    if item is not None:
                        item.status = "failed"
                        item.stage = "collection_failed"
                        item.last_error = f"{type(e).__name__}: {str(e)[:400]}"
                        item.completed_at = datetime.now(timezone.utc)
                if task_id is not None and db is not None:
                    task = await db.get(CollectionTask, task_id)
                    if task is not None:
                        task.progress = max(task.progress, 15 + int(55 * (index + 1) / max(len(unique_results), 1)))
                        task.success_count = stats["items_succeeded"]
                        task.failed_count = stats["items_failed"]
                    if item is not None:
                        db.add(CollectionTaskEvent(
                            task_id=task_id,
                            event_type=f"item.{item.status}",
                            stage=item.stage,
                            payload={"item_id": str(item.id), "platform": item.platform},
                        ))
                    await db.commit()

            # ── Step 3: LLM 批量提取（可选） ──
            if extract_facts and sources:
                # 只对有摘要的来源做提取，保持索引对齐
                extractable: list[tuple[int, dict[str, str]]] = []
                for idx, (url, candidate) in enumerate(sources):
                    r = candidate.result
                    if r.summary or (r.article and r.article.body_text):
                        extractable.append(
                            (
                                idx,
                                {
                                    "content": _candidate_text(candidate),
                                    "context": f"关键词: {query}, 来源: {url}",
                                },
                            )
                        )

                if extractable:
                    if task_id is not None and db is not None:
                        task = await db.get(CollectionTask, task_id)
                        if task is not None:
                            task.stage = "extracting"
                            task.progress = max(task.progress, 75)
                        for src_idx, _ in extractable:
                            source_item = item_by_url.get(normalize_collection_url(sources[src_idx][0]))
                            if source_item is not None:
                                source_item.stage = "extracting"
                                source_item.status = "running"
                        await db.commit()
                    items = [item for _, item in extractable]
                    extractions = await self.llm.abatch_extract(
                        items, max_concurrency=5
                    )

                    for extraction_index, ((src_idx, _), ext) in enumerate(zip(extractable, extractions)):
                        source_item = item_by_url.get(normalize_collection_url(sources[src_idx][0]))
                        if isinstance(ext, ExtractionError):
                            stats["errors"] += 1
                            stats["items_degraded"] += 1
                            if source_item is not None:
                                source_item.status = "partial_success"
                                source_item.stage = "extraction_failed"
                                source_item.last_error = f"ExtractionError: {str(ext)[:400]}"
                                source_item.completed_at = datetime.now(timezone.utc)
                            if task_id is not None and db is not None:
                                task = await db.get(CollectionTask, task_id)
                                if task is not None:
                                    task.degraded_count = stats["items_degraded"]
                                    task.progress = max(task.progress, 75 + int(20 * (extraction_index + 1) / len(extractions)))
                                await db.commit()
                            continue

                        # 重新获取 DB 模型并更新 extra_metadata
                        url = sources[src_idx][0]
                        db_obj = await get_content_source_by_url(url, db)
                        if db_obj is not None:
                            meta = db_obj.extra_metadata or {}
                            meta["llm_extraction"] = ext.model_dump(mode="json")
                            db_obj.extra_metadata = meta
                            await db.commit()
                            created_facts = await persist_extraction_facts(
                                source=db_obj,
                                raw_content=_candidate_text(sources[src_idx][1]),
                                extraction=ext,
                                db=db,
                            )
                            stats["facts_extracted"] += created_facts
                            if source_item is not None:
                                source_item.status = "completed"
                                source_item.stage = "completed"
                                source_item.completed_at = datetime.now(timezone.utc)
                                source_item.result_metadata = {
                                    **(source_item.result_metadata or {}),
                                    "facts_created": created_facts,
                                }
                        if task_id is not None and db is not None:
                            task = await db.get(CollectionTask, task_id)
                            if task is not None:
                                task.progress = max(task.progress, 75 + int(20 * (extraction_index + 1) / len(extractions)))
                            await db.commit()

        finally:
            await self.searxng.close()

        return stats

    async def discover_as_task(
        self,
        query: str,
        platforms: list[str] | None = None,
        time_range: str | None = None,
        max_results_per_platform: int = 20,
        extract_facts: bool = True,
        db: AsyncSession | None = None,
        owner_id: uuid.UUID | None = None,
    ) -> dict[str, Any]:
        """以采集任务的形式执行搜索发现。

        自动创建 CollectionTask 并追踪状态。
        """
        config = {
            "query": query,
            "platforms": platforms,
            "time_range": time_range,
            "max_results_per_platform": max_results_per_platform,
            "extract_facts": extract_facts,
        }

        # 创建任务
        task = await create_task(
            name=f"搜索发现: {query}",
            task_type="searxng_search",
            config=config,
            db=db,
            owner_id=owner_id,
        )

        # 更新为运行中
        await update_task(
            task_id=task.id,
            update_data={"status": "running"},
            db=db,
        )

        try:
            stats = await self.discover_and_collect(
                query=query,
                platforms=platforms,
                time_range=time_range,
                max_results_per_platform=max_results_per_platform,
                extract_facts=extract_facts,
                db=db,
                task_id=task.id,
            )

            # 更新为完成
            await update_task(
                task_id=task.id,
                update_data={
                    "status": "completed",
                    "result_summary": str(stats),
                },
                db=db,
            )
            return {"task_id": str(task.id), **stats}

        except Exception as e:
            try:
                await update_task(
                    task_id=task.id,
                    update_data={"status": "failed", "error_message": str(e)},
                    db=db,
                )
            except Exception as update_err:
                logger.error("更新任务失败状态出错: %s", update_err)
            raise
