"""基于 PostgreSQL 租约的采集任务 Worker。

PostgreSQL 是任务状态事实源。Worker 只领取自己支持的任务类型，使用
FOR UPDATE SKIP LOCKED 防止多进程重复领取，并用租约/心跳支持进程崩溃恢复。
"""

from __future__ import annotations

import asyncio
import json
import logging
import socket
import uuid
from contextlib import suppress
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import and_, or_, select

from app.config import settings
from db.session import AsyncSessionLocal
from models.db import CollectionTask, CollectionTaskEvent
from models.enums import CollectionTaskStatus, CollectionTaskType
from services.search_discovery_service import SearchDiscoveryService

logger = logging.getLogger(__name__)


class CollectionWorker:
    """单进程采集 Worker；多实例安全性由数据库租约保证。"""

    def __init__(self, worker_id: str | None = None) -> None:
        self.worker_id = worker_id or f"{socket.gethostname()}-{uuid.uuid4().hex[:8]}"
        self._stop_event = asyncio.Event()
        self._loop_task: asyncio.Task[None] | None = None

    @property
    def running(self) -> bool:
        return self._loop_task is not None and not self._loop_task.done()

    def start(self) -> None:
        if self.running:
            return
        self._stop_event.clear()
        self._loop_task = asyncio.create_task(
            self.run(),
            name=f"collection-worker-{self.worker_id}",
        )

    async def stop(self) -> None:
        self._stop_event.set()
        if self._loop_task is None:
            return
        try:
            await asyncio.wait_for(self._loop_task, timeout=10)
        except TimeoutError:
            self._loop_task.cancel()
            with suppress(asyncio.CancelledError):
                await self._loop_task
        finally:
            self._loop_task = None

    async def run(self) -> None:
        logger.info("Collection worker started | worker_id=%s", self.worker_id)
        while not self._stop_event.is_set():
            try:
                task_id = await self._claim_next_task()
                if task_id is not None:
                    await self._execute_task(task_id)
                    continue
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("Collection worker loop failed | worker_id=%s", self.worker_id)

            try:
                await asyncio.wait_for(
                    self._stop_event.wait(),
                    timeout=settings.COLLECTION_WORKER_POLL_SECONDS,
                )
            except TimeoutError:
                pass
        logger.info("Collection worker stopped | worker_id=%s", self.worker_id)

    async def _claim_next_task(self) -> uuid.UUID | None:
        now = datetime.now(timezone.utc)
        lease_expires_at = now + timedelta(seconds=settings.COLLECTION_WORKER_LEASE_SECONDS)
        async with AsyncSessionLocal() as db:
            async with db.begin():
                result = await db.execute(
                    select(CollectionTask)
                    .where(
                        CollectionTask.task_type == CollectionTaskType.SEARXNG_SEARCH,
                        or_(
                            CollectionTask.status == CollectionTaskStatus.PENDING,
                            and_(
                                CollectionTask.status == CollectionTaskStatus.RUNNING,
                                or_(
                                    CollectionTask.lease_expires_at.is_(None),
                                    CollectionTask.lease_expires_at < now,
                                ),
                            ),
                        ),
                    )
                    .order_by(CollectionTask.created_at, CollectionTask.id)
                    .with_for_update(skip_locked=True)
                    .limit(1)
                )
                task = result.scalar_one_or_none()
                if task is None:
                    return None

                if task.cancel_requested_at is not None:
                    task.status = CollectionTaskStatus.CANCELLED
                    task.stage = "cancelled"
                    task.completed_at = now
                    task.progress = 100
                    db.add(CollectionTaskEvent(
                        task_id=task.id,
                        event_type="task.cancelled",
                        stage=task.stage,
                    ))
                    return None

                recovered = task.status == CollectionTaskStatus.RUNNING
                task.status = CollectionTaskStatus.RUNNING
                task.stage = "discovering"
                task.started_at = task.started_at or now
                task.lease_owner = self.worker_id
                task.lease_expires_at = lease_expires_at
                task.heartbeat_at = now
                task.progress = max(task.progress, 5)
                db.add(CollectionTaskEvent(
                    task_id=task.id,
                    event_type="task.recovered" if recovered else "task.started",
                    stage=task.stage,
                    payload={"recovered": recovered},
                ))
                return task.id

    async def _execute_task(self, task_id: uuid.UUID) -> None:
        execution_task = asyncio.current_task()
        heartbeat = asyncio.create_task(self._heartbeat(task_id, execution_task))
        try:
            async with AsyncSessionLocal() as db:
                task = await db.get(CollectionTask, task_id)
                if task is None or task.lease_owner != self.worker_id:
                    return
                config = dict(task.config or {})

                service = SearchDiscoveryService(
                    searxng_url=settings.SEARXNG_URL,
                    mediacrawler_url=settings.MEDIACRAWLER_URL,
                    mediacrawler_login_type=settings.MEDIACRAWLER_LOGIN_TYPE,
                    mediacrawler_headless=settings.MEDIACRAWLER_HEADLESS,
                )
                stats = await service.discover_and_collect(
                    query=str(config.get("query", "")).strip(),
                    platforms=config.get("platforms"),
                    time_range=config.get("time_range"),
                    max_results_per_platform=int(config.get("max_results_per_platform", 20)),
                    extract_facts=bool(config.get("extract_facts", True)),
                    db=db,
                    owner_id=task.owner_id,
                    task_id=task.id,
                )
            await self._finish_task(task_id, stats=stats)
        except asyncio.CancelledError:
            if self._stop_event.is_set():
                # 进程关闭时保留租约，过期后由新 Worker 以 recovered 状态接管。
                raise
            # 心跳检测到 cancel_requested_at 后取消当前流水线并完成状态收口。
            await self._finish_task(task_id)
        except Exception as exc:
            logger.exception("Collection task failed | task_id=%s", task_id)
            await self._finish_task(task_id, error=exc)
        finally:
            heartbeat.cancel()
            with suppress(asyncio.CancelledError):
                await heartbeat

    async def _heartbeat(
        self,
        task_id: uuid.UUID,
        execution_task: asyncio.Task[Any] | None,
    ) -> None:
        while True:
            await asyncio.sleep(settings.COLLECTION_WORKER_HEARTBEAT_SECONDS)
            now = datetime.now(timezone.utc)
            async with AsyncSessionLocal() as db:
                async with db.begin():
                    task = await db.get(CollectionTask, task_id, with_for_update=True)
                    if (
                        task is None
                        or task.status != CollectionTaskStatus.RUNNING
                        or task.lease_owner != self.worker_id
                    ):
                        return
                    if task.cancel_requested_at is not None:
                        if execution_task is not None:
                            execution_task.cancel()
                        return
                    task.heartbeat_at = now
                    task.lease_expires_at = now + timedelta(
                        seconds=settings.COLLECTION_WORKER_LEASE_SECONDS,
                    )

    async def _finish_task(
        self,
        task_id: uuid.UUID,
        stats: dict[str, Any] | None = None,
        error: Exception | None = None,
    ) -> None:
        now = datetime.now(timezone.utc)
        async with AsyncSessionLocal() as db:
            async with db.begin():
                task = await db.get(CollectionTask, task_id, with_for_update=True)
                if task is None or task.lease_owner != self.worker_id:
                    return

                if task.cancel_requested_at is not None:
                    task.status = CollectionTaskStatus.CANCELLED
                    event_type = "task.cancelled"
                elif error is not None:
                    task.status = CollectionTaskStatus.FAILED
                    task.error_message = f"采集任务执行失败（{type(error).__name__}）"
                    event_type = "task.failed"
                else:
                    values = stats or {}
                    success_count = int(values.get("items_succeeded", values.get("sources_created", 0)))
                    failed_count = int(values.get("items_failed", values.get("errors", 0)))
                    degraded_count = int(values.get("items_degraded", 0)) + int(
                        values.get("platforms_degraded", 0)
                    )
                    task.success_count = success_count
                    task.failed_count = failed_count
                    task.degraded_count = degraded_count
                    task.total_count = int(values.get("items_total", success_count + failed_count))
                    task.result_summary = json.dumps(values, ensure_ascii=False)
                    if degraded_count or (failed_count and success_count):
                        task.status = CollectionTaskStatus.PARTIAL_SUCCESS
                    elif failed_count and not success_count:
                        task.status = CollectionTaskStatus.FAILED
                    else:
                        task.status = CollectionTaskStatus.COMPLETED
                    event_type = "task.completed"

                task.stage = task.status.value
                task.progress = 100
                task.completed_at = now
                task.lease_owner = None
                task.lease_expires_at = None
                task.heartbeat_at = now
                db.add(CollectionTaskEvent(
                    task_id=task.id,
                    event_type=event_type,
                    stage=task.stage,
                    payload={
                        "status": task.status.value,
                        "stats": stats,
                        "error_type": type(error).__name__ if error else None,
                    },
                ))


async def run_worker_forever() -> None:
    worker = CollectionWorker()
    try:
        await worker.run()
    finally:
        await worker.stop()


if __name__ == "__main__":
    asyncio.run(run_worker_forever())
