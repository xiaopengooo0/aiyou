"""爱游 — 搜索发现编排服务。

编排 SearXNG 搜索 → LLM 结构化提取 → 入库 的完整流程。
复用现有 content_collection_service / collection_task_service。
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from models.enums import ContentFreshness, ContentSourceStatus, ContentSourceType
from models.schemas import ContentSourceCreate
from services.collection_task_service import create_task, update_task
from services.content_collection_service import (
    collect_content_source,
    get_content_source_by_url,
)
from services.llm_extraction_service import ExtractionError, LLMExtractionService
from services.llm_extraction_service import TravelFactExtraction
from services.searxng_client import (
    PLATFORM_SITE_FILTERS,
    SearXNGAsyncClient,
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
}


def map_platforms(platforms: list[str] | None) -> list[str] | None:
    """将前端平台键映射为后端 SearXNG 平台键，去重。"""
    if platforms is None:
        return None
    mapped = {FRONTEND_PLATFORM_MAP.get(p, p) for p in platforms}
    return [p for p in PLATFORM_SITE_FILTERS if p in mapped]


class SearchDiscoveryService:
    """搜索发现服务 — 编排 SearXNG + LLM + 入库。"""

    def __init__(self, searxng_url: str = "http://localhost:8081") -> None:
        self.searxng = SearXNGAsyncClient(base_url=searxng_url)
        self.llm = LLMExtractionService()

    async def discover_and_collect(
        self,
        query: str,
        platforms: list[str] | None = None,
        time_range: str | None = None,
        max_results_per_platform: int = 20,
        extract_facts: bool = True,
        db: AsyncSession | None = None,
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
        stats: dict[str, int] = {
            "sources_created": 0,
            "facts_extracted": 0,
            "errors": 0,
        }
        all_results = []

        try:
            # ── Step 1: 多平台并行搜索 ──
            target_platforms = platforms or list(PLATFORM_SITE_FILTERS.keys())

            unresponsive: list[str] = []

            async def _search_one(platform: str):
                try:
                    resp = await self.searxng.search_platform(
                        platform, query, time_range
                    )
                    unresponsive.extend(resp.unresponsive_engines)
                    return resp.results[:max_results_per_platform]
                except Exception as e:
                    logger.error("搜索失败 [%s]: %s", platform, e)
                    return []

            per_platform = await asyncio.gather(
                *[_search_one(p) for p in target_platforms]
            )
            for results in per_platform:
                all_results.extend(results)

            # URL 去重
            seen_urls: set[str] = set()
            unique_results = []
            for r in all_results:
                if r.url not in seen_urls:
                    seen_urls.add(r.url)
                    unique_results.append(r)

            logger.info(
                "搜索完成: query=%s, 去重前=%d, 去重后=%d",
                query,
                len(all_results),
                len(unique_results),
            )

            if not unique_results and unresponsive:
                logger.warning(
                    "所有搜索引擎无响应: %s", ", ".join(unresponsive)
                )
                stats["warning"] = (
                    f"搜索引擎无响应 ({', '.join(unresponsive)})，"
                    "请检查网络或引擎配置"
                )

            # ── Step 2: 批量入库 ContentSource ──
            sources: list[tuple[str, Any]] = []  # (url, SearXNGResult)
            for r in unique_results:
                source_type_str = infer_source_type(r.url)
                source_type = _map_source_type(source_type_str)

                source_body = ContentSourceCreate(
                    url=r.url,
                    title=r.title,
                    source_type=source_type,
                    status=ContentSourceStatus.ACTIVE,
                    freshness=ContentFreshness.FRESH,
                    summary=r.content[:500] if r.content else None,
                    language="zh-CN",
                    extra_metadata={
                        "searxng_score": r.score,
                        "searxng_engines": r.engines,
                        "searxng_query": query,
                        "discovery_method": "searxng_search",
                        "platform": infer_platform(r.url),
                    },
                )
                try:
                    await collect_content_source(source_body, db)
                    sources.append((r.url, r))
                    stats["sources_created"] += 1
                except Exception as e:
                    logger.error("入库失败 [%s]: %s", r.url, e)
                    stats["errors"] += 1

            # ── Step 3: LLM 批量提取（可选） ──
            if extract_facts and sources:
                # 只对有摘要的来源做提取，保持索引对齐
                extractable: list[tuple[int, dict[str, str]]] = []
                for idx, (url, r) in enumerate(sources):
                    if r.content:
                        extractable.append(
                            (
                                idx,
                                {
                                    "content": r.content or r.title,
                                    "context": f"关键词: {query}, 来源: {url}",
                                },
                            )
                        )

                if extractable:
                    items = [item for _, item in extractable]
                    extractions = await self.llm.abatch_extract(
                        items, max_concurrency=5
                    )

                    for (src_idx, _), ext in zip(extractable, extractions):
                        if isinstance(ext, ExtractionError):
                            stats["errors"] += 1
                            continue

                        # 重新获取 DB 模型并更新 extra_metadata
                        url = sources[src_idx][0]
                        db_obj = await get_content_source_by_url(url, db)
                        if db_obj is not None:
                            meta = db_obj.extra_metadata or {}
                            meta["llm_extraction"] = ext.model_dump(mode="json")
                            db_obj.extra_metadata = meta
                            await db.commit()
                            stats["facts_extracted"] += 1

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


def _map_source_type(type_str: str) -> ContentSourceType:
    """将字符串映射到 ContentSourceType 枚举。"""
    mapping = {
        "article": ContentSourceType.ARTICLE,
        "video": ContentSourceType.VIDEO,
        "social": ContentSourceType.SOCIAL,
        "official": ContentSourceType.OFFICIAL,
        "blog": ContentSourceType.BLOG,
        "mixed": ContentSourceType.MIXED,
    }
    return mapping.get(type_str, ContentSourceType.ARTICLE)
