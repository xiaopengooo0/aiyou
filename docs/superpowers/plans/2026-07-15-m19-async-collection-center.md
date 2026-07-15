# M19 Async Collection Center Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将采集能力升级为由 PostgreSQL 驱动、可恢复、可取消、可重试并通过 SSE 观察的异步任务中心。

**Architecture:** FastAPI 只创建和查询任务；lifespan 内的单例 `CollectionScheduler` 使用 PostgreSQL 租约领取任务，并交给 `CollectionPipeline`。任务、URL 项、事件和三层内容快照共享同一数据库事实源，Repository 通过统一 Unit of Work 保证状态和事件原子提交；第三方采集能力只暴露为 `ExternalGateway` 协议。

**Tech Stack:** Python 3.12、FastAPI、asyncio、SQLAlchemy AsyncSession、Alembic、PostgreSQL 15、httpx、Beautiful Soup、Pydantic 2、Server-Sent Events、Vue 3/TypeScript（仅契约同步）。

## Global Constraints

- 必须先通过 `2026-07-15-m18-delivery-baseline.md` 的 Completion Gate。
- 实现过程不派生子代理；执行时使用 `superpowers:executing-plans`。
- M19 使用单个 Uvicorn worker、单进程调度器；不引入 ARQ、Celery 或 Redis 队列。
- PostgreSQL 是任务状态、租约、事件和快照的唯一事实源。
- 全局同时执行 1 个任务；任务内 URL 并发默认 3、最大 5。
- 租约 30 秒、心跳 10 秒；租约过期且心跳超过 60 秒才允许恢复。
- 自动重试最多 2 次，退避约 2 秒、8 秒并加入抖动。
- SSE 空闲心跳 15 秒，支持 `Last-Event-ID`；JSON 轮询读取同一事件表。
- 原始快照直接存 PostgreSQL，压缩后单条不超过 2 MB，默认保留 30 天。
- Crawl4AI/MediaCrawler 具体接入不属于 M19；只定义可替换接口。
- Cookie、API Key、正文和未脱敏 URL 不得写入日志或事件。
- 所有任务 API 按 `owner_id` 隔离，历史 `owner_id IS NULL` 任务不向普通用户返回。
- 每个任务遵循 TDD，并以独立 Git 提交结束。

---

## File Map

### Create

- `server/models/collection_schemas.py`：采集任务输入输出契约。
- `server/db/migrations/versions/20260715_0002_collection_task_foundation.py`：M19 schema。
- `server/services/collection/__init__.py`：采集领域包。
- `server/services/collection/contracts.py`：Gateway、候选和采集文档协议。
- `server/services/collection/errors.py`：稳定错误码和重试分类。
- `server/services/collection/progress.py`：阶段权重和单调进度。
- `server/services/collection/url_safety.py`：URL 规范化、脱敏和 SSRF 防护。
- `server/services/collection/repository.py`：任务和任务项 Repository。
- `server/services/collection/events.py`：事件追加和游标读取。
- `server/services/collection/state_machine.py`：合法状态转换。
- `server/services/collection/uow.py`：共享 AsyncSession 事务边界。
- `server/services/collection/snapshots.py`：快照压缩、截断和持久化。
- `server/services/collection/scoring.py`：候选预评分。
- `server/services/collection/gateways.py`：SearXNG 和安全 HTTP 默认实现。
- `server/services/collection/content_processing.py`：正文清洗和 LLM 提取适配。
- `server/services/collection/pipeline.py`：任务级流水线。
- `server/services/collection/item_processor.py`：URL 级处理和自动重试。
- `server/services/collection/scheduler.py`：租约领取、心跳、恢复和停止。
- `server/services/collection/task_service.py`：API 用例层。
- `server/services/collection/streaming.py`：SSE 事件生成。
- `server/services/collection/logging_context.py`：结构化任务日志字段。
- `server/tests/unit/collection/`：纯领域测试。
- `server/tests/unit/collection/test_logging_context.py`：日志脱敏回归测试。
- `server/tests/integration/collection/`：PostgreSQL Repository/流水线测试。
- `server/tests/e2e/test_collection_task.py`：Compose 全链路验收。
- `server/tests/fixtures/collection_source_app.py`：固定搜索和网页响应服务。
- `docker-compose.test.yml`：确定性 E2E Compose 覆盖。

### Modify

- `server/models/enums.py`、`server/models/db.py`、`server/models/__init__.py`：M19 ORM。
- `server/models/schemas.py`：兼容导出新的采集 schema。
- `server/db/migrations/env.py`：注册新增 ORM。
- `server/api/v1/collection.py`：改为异步任务 API。
- `server/app/config.py`、`server/app/lifespan.py`：调度器配置和生命周期。
- `server/services/health_service.py`：readiness 检查调度器状态。
- `server/services/search_discovery_service.py`：移除请求内长任务入口。
- `server/services/collection_task_service.py`：保留窄兼容层。
- `server/scripts/import_content.py`：使用内部状态转换接口。
- `pyproject.toml`、`server/requirements.txt`：Beautiful Soup 依赖。
- `web/src/types/index.ts`、`web/src/api/index.ts`：同步新 API 类型，不建设 M21 页面。
- `docs/DEVELOPMENT.md`、`docs/CHANGELOG.md`：运行和验收说明。

---

### Task 1: Add Persistent Task, Item, Event, and Snapshot Models

**Files:**

- Modify: `server/models/enums.py`
- Modify: `server/models/db.py`
- Modify: `server/models/__init__.py`
- Modify: `server/models/schemas.py`
- Modify: `server/db/migrations/env.py`
- Create: `server/models/collection_schemas.py`
- Create: `server/db/migrations/versions/20260715_0002_collection_task_foundation.py`
- Create: `server/tests/integration/collection/test_schema.py`
- Modify: `server/tests/integration/test_migrations.py`

**Interfaces:**

- Produces ORM: `CollectionTask`, `CollectionTaskItem`, `CollectionTaskEvent`, `ContentSnapshot`.
- Produces enums: `CollectionTaskStage`, `CollectionTaskItemStatus`, `CollectionRetryMode` and `PARTIAL_SUCCESS` status.
- Produces request union `CollectionTaskCreate` and response schemas used by Tasks 3–10.

- [ ] **Step 1: Write the failing schema integration test**

创建 `server/tests/integration/collection/test_schema.py`：

```python
from __future__ import annotations

import asyncio
import asyncpg
import pytest
from sqlalchemy.engine import make_url

from tests.helpers.postgres import recreate_database, run_alembic, test_database_url


async def _columns(url_text: str, table: str) -> set[str]:
    url = make_url(url_text)
    conn = await asyncpg.connect(
        user=url.username,
        password=url.password,
        host=url.host,
        port=url.port or 5432,
        database=url.database,
    )
    try:
        rows = await conn.fetch(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema='public' AND table_name=$1",
            table,
        )
        return {row["column_name"] for row in rows}
    finally:
        await conn.close()


@pytest.mark.integration
def test_collection_foundation_schema() -> None:
    url = test_database_url()
    recreate_database(url)
    result = run_alembic(url, "upgrade", "head")
    assert result.returncode == 0, result.stderr

    task_columns = asyncio.run(_columns(url, "collection_tasks"))
    assert {"owner_id", "stage", "progress", "lease_owner", "event_cursor"} <= task_columns
    assert asyncio.run(_columns(url, "collection_task_items"))
    assert asyncio.run(_columns(url, "collection_task_events"))
    assert {"raw_payload", "cleaned_text", "structured_data"} <= asyncio.run(
        _columns(url, "content_snapshots")
    )
```

- [ ] **Step 2: Run the test and verify the migration is missing**

Run:

```powershell
uv run pytest server/tests/integration/collection/test_schema.py -v -m integration
```

Expected: FAIL because M19 columns and three new tables do not exist.

- [ ] **Step 3: Define enums and typed API schemas**

在 `server/models/enums.py` 增加：

```python
class CollectionTaskStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    PARTIAL_SUCCESS = "partial_success"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class CollectionTaskStage(str, enum.Enum):
    SEARCHING = "searching"
    FILTERING = "filtering"
    CRAWLING = "crawling"
    CLEANING = "cleaning"
    EXTRACTING = "extracting"
    SCORING = "scoring"
    PERSISTING = "persisting"


class CollectionTaskItemStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    SKIPPED = "skipped"
    CANCELLED = "cancelled"


class CollectionRetryMode(str, enum.Enum):
    FAILED_ITEMS = "failed_items"
    ALL = "all"
```

创建 `server/models/collection_schemas.py`，至少完整定义：

```python
from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from models.enums import (
    CollectionRetryMode,
    CollectionTaskItemStatus,
    CollectionTaskStage,
    CollectionTaskStatus,
)


class SearxngTaskCreate(BaseModel):
    task_type: Literal["searxng_search"]
    name: str = Field(min_length=1, max_length=200)
    target_platform: str | None = Field(None, max_length=50)
    query: str = Field(min_length=1, max_length=500)
    platforms: list[str] = Field(default_factory=list, max_length=8)
    time_range: Literal["day", "week", "month", "year"] | None = None
    max_results: int = Field(20, ge=1, le=100)
    max_fetch_items: int = Field(3, ge=0, le=10)
    url_concurrency: int = Field(3, ge=1, le=5)
    extract_facts: bool = True


class UrlFetchTaskCreate(BaseModel):
    task_type: Literal["url_fetch"]
    name: str = Field(min_length=1, max_length=200)
    target_platform: str | None = Field(None, max_length=50)
    urls: list[str] = Field(min_length=1, max_length=100)
    url_concurrency: int = Field(3, ge=1, le=5)
    extract_facts: bool = True


class BatchImportTaskCreate(BaseModel):
    task_type: Literal["batch_import"]
    name: str = Field(min_length=1, max_length=200)
    target_platform: str | None = Field(None, max_length=50)
    sources: list[dict[str, Any]] = Field(min_length=1, max_length=100)


CollectionTaskCreate = Annotated[
    SearxngTaskCreate | UrlFetchTaskCreate | BatchImportTaskCreate,
    Field(discriminator="task_type"),
]


class CollectionTaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    owner_id: UUID | None
    name: str
    task_type: str
    status: CollectionTaskStatus
    stage: CollectionTaskStage | None
    progress: int
    total_items: int
    processed_items: int
    success_items: int
    failed_items: int
    statistics: dict[str, Any]
    parent_task_id: UUID | None
    retry_mode: CollectionRetryMode | None
    event_cursor: int
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime
    updated_at: datetime


class CollectionTaskItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    task_id: UUID
    source_url: str
    source_platform: str | None
    status: CollectionTaskItemStatus
    stage: CollectionTaskStage | None
    search_rank: int | None
    candidate_score: float | None
    attempt_count: int
    error_code: str | None
    error_summary: str | None
    content_source_id: UUID | None


class CollectionTaskEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    task_id: UUID
    event_type: str
    stage: CollectionTaskStage | None
    progress: int | None
    item_id: UUID | None
    payload: dict[str, Any]
    created_at: datetime


class RetryTaskRequest(BaseModel):
    mode: CollectionRetryMode = CollectionRetryMode.FAILED_ITEMS
```

从 `server/models/schemas.py` 删除旧采集 schema 定义，并在底部显式 re-export 新类，避免旧 import 立即失效。

- [ ] **Step 4: Add the ORM fields and migration**

在 `server/models/db.py` 扩展 `CollectionTask`，并新增三个模型。字段必须与以下数据库结构一致：

```python
owner_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"), index=True)
stage: Mapped[CollectionTaskStage | None] = mapped_column(Enum(CollectionTaskStage))
progress: Mapped[int] = mapped_column(SmallInteger, default=0)
total_items: Mapped[int] = mapped_column(Integer, default=0)
processed_items: Mapped[int] = mapped_column(Integer, default=0)
success_items: Mapped[int] = mapped_column(Integer, default=0)
failed_items: Mapped[int] = mapped_column(Integer, default=0)
heartbeat_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
lease_owner: Mapped[str | None] = mapped_column(String(64))
lease_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
cancel_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
idempotency_key: Mapped[str | None] = mapped_column(String(128))
request_hash: Mapped[str | None] = mapped_column(String(64))
parent_task_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("collection_tasks.id"))
retry_mode: Mapped[CollectionRetryMode | None] = mapped_column(Enum(CollectionRetryMode))
event_cursor: Mapped[int] = mapped_column(BigInteger, default=0)
statistics: Mapped[dict] = mapped_column(JSONB, default=dict)
finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
```

历史任务的 `request_hash` 保持空值；Repository 创建的新任务必须写入 64 位 SHA-256。`CollectionTaskItem`、`CollectionTaskEvent`、`ContentSnapshot` 使用规格中的全部字段，并满足：

```python
UniqueConstraint("task_id", "normalized_url", name="uq_task_item_url")
UniqueConstraint("task_item_id", "version", name="uq_snapshot_item_version")
UniqueConstraint("owner_id", "idempotency_key", name="uq_task_owner_idempotency")
CheckConstraint("progress BETWEEN 0 AND 100", name="ck_task_progress")
```

创建 revision `20260715_0002`：

```python
revision = "20260715_0002"
down_revision = "20260521_0001"
```

迁移必须执行以下操作：

```python
op.execute("ALTER TYPE collectiontaskstatus ADD VALUE IF NOT EXISTS 'partial_success'")
op.alter_column("collection_tasks", "completed_at", new_column_name="finished_at")
```

随后添加上述任务列，创建 `collectiontaskstage`、`collectiontaskitemstatus`、`collectionretrymode` PostgreSQL enum，创建三张新表及索引。`downgrade()` 反向删除三张表和新增列，并把 `finished_at` 改回 `completed_at`；PostgreSQL enum 中已增加的 `partial_success` 保留，避免危险的 enum 重建。

在 `server/models/__init__.py` 和迁移 `env.py` 导入三个新 ORM，保证 metadata 完整。

将 `server/tests/integration/test_migrations.py` 的 expected head 从 `20260521_0001` 更新为 `20260715_0002`，继续执行 upgrade → downgrade base → upgrade head 全链路。

- [ ] **Step 5: Run schema and migration regression tests**

Run:

```powershell
uv run pytest server/tests/integration/collection/test_schema.py server/tests/integration/test_migrations.py -v -m integration
```

Expected: both tests pass; Alembic head is `20260715_0002`.

- [ ] **Step 6: Commit**

```powershell
git add server/models server/db/migrations server/tests/integration/collection/test_schema.py server/tests/integration/test_migrations.py
git commit -m "feat(collection): add persistent task foundation"
```

---

### Task 2: Implement Pure Domain Rules and URL Safety

**Files:**

- Create: `server/services/collection/__init__.py`
- Create: `server/services/collection/errors.py`
- Create: `server/services/collection/progress.py`
- Create: `server/services/collection/url_safety.py`
- Create: `server/tests/unit/collection/test_errors.py`
- Create: `server/tests/unit/collection/test_progress.py`
- Create: `server/tests/unit/collection/test_url_safety.py`

**Interfaces:**

- Produces: `classify_error(exc, status_code) -> ErrorDecision` and `classify_exception(exc) -> ErrorDecision`.
- Produces: `stage_progress(stage, completed, total, previous) -> int`.
- Produces: `normalize_url`, `redact_url`, `resolve_and_validate_url`.

- [ ] **Step 1: Write failing pure-domain tests**

创建测试覆盖以下精确断言：

```python
assert classify_error(None, 429).retryable is True
assert classify_error(None, 403).code == "needs_auth"
assert classify_error(TimeoutError(), None).code == "timeout"
assert classify_exception(ExternalRequestError(403)).code == "needs_auth"
assert stage_progress(CollectionTaskStage.CRAWLING, 1, 2, 20) == 38
assert stage_progress(CollectionTaskStage.SEARCHING, 0, 0, 55) == 55
assert normalize_url("HTTPS://Example.COM:443/a?utm_source=x&id=7#top") == "https://example.com/a?id=7"
assert redact_url("https://example.com/a?token=secret#x") == "https://example.com/a"
assert is_forbidden_ip(ipaddress.ip_address("127.0.0.1")) is True
assert is_forbidden_ip(ipaddress.ip_address("169.254.169.254")) is True
assert is_forbidden_ip(ipaddress.ip_address("8.8.8.8")) is False
```

- [ ] **Step 2: Run tests and verify imports fail**

```powershell
uv run pytest server/tests/unit/collection/test_errors.py server/tests/unit/collection/test_progress.py server/tests/unit/collection/test_url_safety.py -v
```

Expected: FAIL because the collection domain package does not exist.

- [ ] **Step 3: Implement stable error decisions**

在 `errors.py` 定义：

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class ErrorDecision:
    code: str
    retryable: bool
    summary: str


class ExternalRequestError(Exception):
    def __init__(self, status_code: int) -> None:
        self.status_code = status_code
        super().__init__(f"external request failed with status {status_code}")


def classify_error(exc: Exception | None, status_code: int | None) -> ErrorDecision:
    if isinstance(exc, TimeoutError):
        return ErrorDecision("timeout", True, "外部请求超时")
    if status_code == 429:
        return ErrorDecision("rate_limited", True, "上游限流")
    if status_code is not None and 500 <= status_code <= 599:
        return ErrorDecision("upstream_error", True, "上游服务暂时不可用")
    if status_code in {401, 403}:
        return ErrorDecision("needs_auth", False, "来源需要登录或拒绝访问")
    if status_code is not None and 400 <= status_code <= 499:
        return ErrorDecision("http_client_error", False, "来源请求不可处理")
    if isinstance(exc, ValueError):
        return ErrorDecision("invalid_input", False, "输入无效")
    return ErrorDecision("connection_error", True, "外部连接失败")


def classify_exception(exc: Exception) -> ErrorDecision:
    status_code = exc.status_code if isinstance(exc, ExternalRequestError) else None
    return classify_error(exc, status_code)
```

- [ ] **Step 4: Implement monotonic progress and SSRF checks**

`progress.py` 使用固定区间：

```python
STAGE_RANGES = {
    CollectionTaskStage.SEARCHING: (0, 10),
    CollectionTaskStage.FILTERING: (10, 20),
    CollectionTaskStage.CRAWLING: (20, 55),
    CollectionTaskStage.CLEANING: (55, 65),
    CollectionTaskStage.EXTRACTING: (65, 80),
    CollectionTaskStage.SCORING: (80, 90),
    CollectionTaskStage.PERSISTING: (90, 100),
}


def stage_progress(stage, completed: int, total: int, previous: int) -> int:
    start, end = STAGE_RANGES[stage]
    fraction = 0.0 if total <= 0 else min(max(completed / total, 0.0), 1.0)
    calculated = round(start + (end - start) * fraction)
    return min(100, max(previous, calculated))
```

`url_safety.py` 只允许 HTTP(S)，移除 `utm_*`、`fbclid`、`gclid`，保留其余 query；用 `asyncio.get_running_loop().getaddrinfo()` 解析全部地址并拒绝 `is_private`、`is_loopback`、`is_link_local`、`is_multicast`、`is_reserved`、`is_unspecified`。`resolve_and_validate_url(url, allow_hosts)` 仅允许 allowlist 中的本地主机绕过私网拒绝。

- [ ] **Step 5: Run unit tests and commit**

```powershell
uv run pytest server/tests/unit/collection/test_errors.py server/tests/unit/collection/test_progress.py server/tests/unit/collection/test_url_safety.py -v
git add server/services/collection server/tests/unit/collection
git commit -m "feat(collection): add task rules and URL safety"
```

Expected: all focused tests pass.

---

### Task 3: Implement Task Repository, Ownership, Idempotency, and Leases

**Files:**

- Create: `server/services/collection/repository.py`
- Create: `server/tests/integration/collection/test_task_repository.py`

**Interfaces:**

- Produces: `TaskRepository(session: AsyncSession)`.
- Produces methods: `create`, `get_owned`, `list_owned`, `add_items`, `claim_next`, `heartbeat`, `recover_interrupted`, `request_cancel`, `create_retry`.
- Consumes ORM/schema from Task 1 and canonical URL/hash helpers from Task 2.

- [ ] **Step 1: Write failing Repository integration tests**

测试必须覆盖：

```python
first = await repository.create(owner_id, request, "same-key")
second = await repository.create(owner_id, request, "same-key")
assert second.task.id == first.task.id
assert second.reused is True

with pytest.raises(IdempotencyConflict):
    await repository.create(owner_id, different_request, "same-key")

claimed = await repository.claim_next("worker-a", now)
assert claimed.lease_owner == "worker-a"
assert claimed.lease_expires_at == now + timedelta(seconds=30)
assert await second_repository.claim_next("worker-b", now) is None

assert await repository.get_owned(task.id, another_user_id) is None
```

另写恢复测试：只有 `lease_expires_at < now` 且 `heartbeat_at < now - 60s` 的 running 任务会被恢复为 pending。

- [ ] **Step 2: Run tests and verify Repository is missing**

```powershell
uv run pytest server/tests/integration/collection/test_task_repository.py -v -m integration
```

Expected: FAIL importing `TaskRepository`.

- [ ] **Step 3: Implement canonical request hashing and creation**

在 `repository.py` 定义：

```python
from dataclasses import dataclass
from hashlib import sha256
import json


class IdempotencyConflict(Exception):
    pass


@dataclass(frozen=True)
class CreateTaskResult:
    task: CollectionTask
    reused: bool


def request_hash(request: BaseModel) -> str:
    payload = request.model_dump(mode="json", exclude_none=True)
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256(canonical.encode("utf-8")).hexdigest()
```

`TaskRepository.create()` 先按 `(owner_id, idempotency_key)` 查询：hash 相同返回已有任务；hash 不同抛出 `IdempotencyConflict`。无已有记录时写入规范化 `config`、`request_hash`、`owner_id` 和 `pending` 状态。

Repository 的 public signatures 固定为：

- `create(owner_id: UUID | None, request: CollectionTaskCreate, idempotency_key: str | None) -> CreateTaskResult`
- `get(task_id: UUID, for_update: bool = False) -> CollectionTask | None`
- `get_owned(task_id: UUID, owner_id: UUID) -> CollectionTask | None`
- `list_owned(owner_id: UUID, filters, limit: int, offset: int) -> list[CollectionTask]`
- `list_items(task_id: UUID, filters, limit: int, offset: int) -> list[CollectionTaskItem]`
- `add_items(task_id: UUID, candidates: list[Candidate]) -> list[CollectionTaskItem]`
- `claim_next(lease_owner: str, now: datetime) -> CollectionTask | None`
- `heartbeat(task_id: UUID, lease_owner: str, now: datetime) -> bool`
- `recover_interrupted(now: datetime) -> list[CollectionTask]`
- `request_cancel(task_id: UUID, owner_id: UUID, now: datetime) -> CollectionTask | None`
- `create_retry(source: CollectionTask, mode: CollectionRetryMode, idempotency_key: str | None) -> CreateTaskResult`

返回类型和参数名不得在后续任务中改名。

- [ ] **Step 4: Implement lease and recovery SQL**

`claim_next()` 使用一条事务内查询：

```python
stmt = (
    select(CollectionTask)
    .where(CollectionTask.status == CollectionTaskStatus.PENDING)
    .where(
        or_(
            CollectionTask.lease_expires_at.is_(None),
            CollectionTask.lease_expires_at < now,
        )
    )
    .order_by(CollectionTask.created_at, CollectionTask.id)
    .with_for_update(skip_locked=True)
    .limit(1)
)
```

领取后原子设置 `running`、`lease_owner`、`lease_expires_at=now+30s`、`heartbeat_at=now`，仅在空值时设置 `started_at`。`heartbeat()` 必须同时匹配 task id、running 状态和 lease owner。`recover_interrupted()` 同时检查租约过期与 60 秒心跳阈值，清空 lease 并恢复 pending。

`add_items()` 对 `(task_id, normalized_url)` 使用唯一约束防重。`create_retry()` 新建任务、复制规范化输入并写入 `parent_task_id`/`retry_mode`，不得修改原任务。

- [ ] **Step 5: Run Repository tests and commit**

```powershell
uv run pytest server/tests/integration/collection/test_task_repository.py -v -m integration
git add server/services/collection/repository.py server/tests/integration/collection/test_task_repository.py
git commit -m "feat(collection): add leased task repository"
```

Expected: ownership、幂等、互斥领取、心跳和恢复测试全部通过。

---

### Task 4: Add Atomic Events, Unit of Work, and State Transitions

**Files:**

- Create: `server/services/collection/events.py`
- Create: `server/services/collection/state_machine.py`
- Create: `server/services/collection/uow.py`
- Create: `server/tests/integration/collection/test_events_and_state.py`

**Interfaces:**

- Produces: `CollectionUnitOfWork(session_factory)` with `.tasks` and `.events`; Task 5 adds `.snapshots` after the snapshot Repository exists.
- Produces: `TaskEventStore.append()` and `TaskEventStore.list_after()`.
- Produces: `transition_task(uow, task, target, event_type, payload)`.

- [ ] **Step 1: Write failing atomicity and transition tests**

创建集成测试，验证：

```python
async with uow_factory() as uow:
    task = await uow.tasks.get(task_id)
    event = await transition_task(
        uow, task, CollectionTaskStatus.RUNNING, "task_started", {}
    )
assert event.id == refreshed_task.event_cursor
assert refreshed_task.status == CollectionTaskStatus.RUNNING

with pytest.raises(InvalidTaskTransition):
    async with uow_factory() as uow:
        task = await uow.tasks.get(task_id)
        await transition_task(
            uow, task, CollectionTaskStatus.COMPLETED, "invalid", {}
        )

async with uow_factory() as uow:
    await uow.events.append(task_id, "rolled_back", None, None, None, {})
    raise RuntimeError("force rollback")
assert await event_count(task_id, "rolled_back") == 0
```

另验证 `list_after(task_id, event_id, limit)` 严格按全局事件 ID 升序返回。

- [ ] **Step 2: Run tests and verify the transaction layer is missing**

```powershell
uv run pytest server/tests/integration/collection/test_events_and_state.py -v -m integration
```

Expected: FAIL importing Unit of Work/Event Store。

- [ ] **Step 3: Implement the Unit of Work**

创建 `uow.py`：

```python
from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from services.collection.events import TaskEventStore
from services.collection.repository import TaskRepository


class CollectionUnitOfWork:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def __aenter__(self) -> "CollectionUnitOfWork":
        self.session = self._session_factory()
        self.tasks = TaskRepository(self.session)
        self.events = TaskEventStore(self.session)
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        try:
            if exc_type is None:
                await self.session.commit()
            else:
                await self.session.rollback()
        finally:
            await self.session.close()
```

- [ ] **Step 4: Implement event append and legal transitions**

`events.py`：

```python
class TaskEventStore:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def append(
        self,
        task_id: UUID,
        event_type: str,
        stage: CollectionTaskStage | None,
        progress: int | None,
        item_id: UUID | None,
        payload: dict,
    ) -> CollectionTaskEvent:
        event = CollectionTaskEvent(
            task_id=task_id,
            event_type=event_type,
            stage=stage,
            progress=progress,
            item_id=item_id,
            payload=payload,
        )
        self.session.add(event)
        await self.session.flush()
        task = await self.session.get(CollectionTask, task_id, with_for_update=True)
        task.event_cursor = event.id
        return event

    async def list_after(self, task_id: UUID, after: int, limit: int = 100):
        result = await self.session.execute(
            select(CollectionTaskEvent)
            .where(CollectionTaskEvent.task_id == task_id)
            .where(CollectionTaskEvent.id > after)
            .order_by(CollectionTaskEvent.id)
            .limit(min(limit, 500))
        )
        return list(result.scalars())
```

`state_machine.py` 的允许转换固定为：

```python
ALLOWED_TRANSITIONS = {
    CollectionTaskStatus.PENDING: {
        CollectionTaskStatus.RUNNING,
        CollectionTaskStatus.CANCELLED,
    },
    CollectionTaskStatus.RUNNING: {
        CollectionTaskStatus.COMPLETED,
        CollectionTaskStatus.PARTIAL_SUCCESS,
        CollectionTaskStatus.FAILED,
        CollectionTaskStatus.CANCELLED,
    },
    CollectionTaskStatus.PARTIAL_SUCCESS: set(),
    CollectionTaskStatus.COMPLETED: set(),
    CollectionTaskStatus.FAILED: set(),
    CollectionTaskStatus.CANCELLED: set(),
}
```

`transition_task()` 校验转换，更新状态/终态时间，并在同一 UoW 调用 `events.append()`。

```python
class InvalidTaskTransition(Exception):
    pass


async def transition_task(
    uow: CollectionUnitOfWork,
    task: CollectionTask,
    target: CollectionTaskStatus,
    event_type: str,
    payload: dict,
) -> CollectionTaskEvent:
    if target not in ALLOWED_TRANSITIONS[task.status]:
        raise InvalidTaskTransition(f"{task.status.value}->{target.value}")
    task.status = target
    if target in {
        CollectionTaskStatus.COMPLETED,
        CollectionTaskStatus.PARTIAL_SUCCESS,
        CollectionTaskStatus.FAILED,
    }:
        task.progress = 100
        task.finished_at = datetime.now(timezone.utc)
    elif target == CollectionTaskStatus.CANCELLED:
        task.finished_at = datetime.now(timezone.utc)
    return await uow.events.append(
        task.id,
        event_type,
        task.stage,
        task.progress,
        None,
        payload,
    )
```

- [ ] **Step 5: Verify and commit**

```powershell
uv run pytest server/tests/integration/collection/test_events_and_state.py -v -m integration
git add server/services/collection/events.py server/services/collection/state_machine.py server/services/collection/uow.py server/tests/integration/collection/test_events_and_state.py
git commit -m "feat(collection): persist atomic task events"
```

---

### Task 5: Persist Three-Layer Content Snapshots

**Files:**

- Modify: `server/services/collection/snapshots.py`
- Modify: `server/services/collection/uow.py`
- Create: `server/tests/unit/collection/test_snapshot_compression.py`
- Create: `server/tests/integration/collection/test_snapshot_repository.py`

**Interfaces:**

- Produces: `compress_raw(raw: bytes, max_bytes=2_097_152) -> CompressedRaw`.
- Produces: `ContentSnapshotRepository.save_version(task_item_id, raw, cleaned_text, structured_data, content_type, charset, collected_at)`, `.latest_for_item(item_id)` and `.clear_expired_raw(now, limit)`.

- [ ] **Step 1: Write failing compression and persistence tests**

单元测试使用不可压缩数据并断言：

```python
payload = bytes(range(256)) * 20_000
result = compress_raw(payload, max_bytes=64_000)
assert len(result.payload) <= 64_000
assert result.truncated is True
assert result.original_size == len(payload)
assert zlib.decompress(result.payload) == payload[: result.stored_size]
```

集成测试保存一个版本并断言：

```python
snapshot = await repository.save_version(
    task_item_id=item.id,
    raw=b"<html>raw</html>",
    cleaned_text="raw",
    structured_data={"destination": "大理"},
    content_type="text/html",
    charset="utf-8",
    collected_at=now,
)
assert snapshot.version == 1
assert snapshot.expires_at == now + timedelta(days=30)
assert (await repository.latest_for_item(item.id)).id == snapshot.id

cleared = await repository.clear_expired_raw(now + timedelta(days=31), limit=100)
assert cleared == 1
latest = await repository.latest_for_item(item.id)
assert latest.raw_payload is None
assert latest.cleaned_text == "raw"
```

- [ ] **Step 2: Run tests and verify snapshot persistence is missing**

```powershell
uv run pytest server/tests/unit/collection/test_snapshot_compression.py server/tests/integration/collection/test_snapshot_repository.py -v
```

Expected: FAIL because compression and Repository methods do not exist.

- [ ] **Step 3: Implement bounded compression**

在 `snapshots.py` 定义：

```python
from dataclasses import dataclass
import hashlib
import zlib

MAX_COMPRESSED_BYTES = 2 * 1024 * 1024


@dataclass(frozen=True)
class CompressedRaw:
    payload: bytes
    original_size: int
    stored_size: int
    compressed_size: int
    truncated: bool
    content_hash: str


def compress_raw(raw: bytes, max_bytes: int = MAX_COMPRESSED_BYTES) -> CompressedRaw:
    original_size = len(raw)
    digest = hashlib.sha256(raw).hexdigest()
    compressed = zlib.compress(raw, level=6)
    if len(compressed) <= max_bytes:
        return CompressedRaw(
            compressed, original_size, original_size, len(compressed), False, digest
        )

    low, high = 0, len(raw)
    best = zlib.compress(b"", level=6)
    best_size = 0
    while low <= high:
        middle = (low + high) // 2
        candidate = zlib.compress(raw[:middle], level=6)
        if len(candidate) <= max_bytes:
            best, best_size = candidate, middle
            low = middle + 1
        else:
            high = middle - 1
    return CompressedRaw(
        best, original_size, best_size, len(best), True, digest
    )
```

- [ ] **Step 4: Implement versioned persistence**

`save_version()` 在同一事务锁定该 item 的最新版本，使用 `coalesce(max(version), 0) + 1`，保存压缩算法 `zlib`、大小、hash、`raw_truncated` 和 `expires_at=collected_at+30d`。`structured_data` 必须是 JSON 可序列化 dict；正文和结构化结果不因原始层截断而丢弃。`raw_payload` 列必须可空。`clear_expired_raw(now, limit)` 每次最多把 100 个 `expires_at < now` 的 `raw_payload` 置空，并保留清洗正文、结构化结果和大小/hash 元数据；任务和事件不在 M19 自动删除。

同时修改 `CollectionUnitOfWork.__aenter__()`：

```python
from services.collection.snapshots import ContentSnapshotRepository

self.snapshots = ContentSnapshotRepository(self.session)
```

- [ ] **Step 5: Verify and commit**

```powershell
uv run pytest server/tests/unit/collection/test_snapshot_compression.py server/tests/integration/collection/test_snapshot_repository.py -v
git add server/services/collection/snapshots.py server/services/collection/uow.py server/tests/unit/collection/test_snapshot_compression.py server/tests/integration/collection/test_snapshot_repository.py
git commit -m "feat(collection): persist bounded content snapshots"
```

---

### Task 6: Add External Gateway, Candidate Scoring, Cleaning, and Extraction Boundaries

**Files:**

- Create: `server/services/collection/contracts.py`
- Create: `server/services/collection/scoring.py`
- Create: `server/services/collection/gateways.py`
- Create: `server/services/collection/content_processing.py`
- Modify: `pyproject.toml`
- Modify: `server/requirements.txt`
- Create: `server/tests/unit/collection/test_scoring.py`
- Create: `server/tests/unit/collection/test_gateway.py`
- Create: `server/tests/unit/collection/test_content_processing.py`

**Interfaces:**

- Produces Protocol: `ExternalGateway.discover(request)` and `.fetch(url)`.
- Produces values: `Candidate`, `FetchedDocument`, `CandidateSignals`.
- Produces: `score_candidate(signals)`, `clean_document(document)`, `TravelFactExtractor.extract(text, context)`.

- [ ] **Step 1: Write failing boundary tests**

测试以下行为：

```python
signals = CandidateSignals(90, 80, 70, 60, 50, 100)
assert score_candidate(signals) == 77.5

cleaned = clean_html(
    "<html><script>x()</script><nav>menu</nav><article><h1>大理</h1><p>环洱海路线</p></article></html>"
)
assert cleaned == "大理\n环洱海路线"

with pytest.raises(UnsafeUrlError):
    await gateway.fetch("http://169.254.169.254/latest/meta-data")

document = await gateway.fetch("https://example.com/guide")
assert document.content_type == "text/html"
assert len(document.body) <= gateway.max_response_bytes
```

- [ ] **Step 2: Run tests and verify interfaces are missing**

```powershell
uv run pytest server/tests/unit/collection/test_scoring.py server/tests/unit/collection/test_gateway.py server/tests/unit/collection/test_content_processing.py -v
```

Expected: FAIL importing contracts/scoring/gateway modules.

- [ ] **Step 3: Define contracts and deterministic scoring**

`contracts.py`：

```python
from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True)
class DiscoveryRequest:
    query: str
    platforms: list[str]
    time_range: str | None
    max_results: int


@dataclass(frozen=True)
class Candidate:
    url: str
    title: str
    summary: str
    platform: str | None
    search_rank: int
    published_at: str | None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class FetchedDocument:
    url: str
    status_code: int
    content_type: str
    charset: str | None
    body: bytes


class ExternalGateway(Protocol):
    async def discover(self, request: DiscoveryRequest) -> list[Candidate]:
        raise NotImplementedError

    async def fetch(self, url: str) -> FetchedDocument:
        raise NotImplementedError

    async def close(self) -> None:
        raise NotImplementedError
```

`scoring.py` 使用已确定权重：相关度 30%、来源可信度 20%、时效性 15%、摘要完整度 15%、差异度 10%、平台偏好 10%。每个信号限制 0–100，结果保留一位小数。分层常量：`FETCH_THRESHOLD=75`、`SUMMARY_THRESHOLD=60`。

- [ ] **Step 4: Implement safe default adapters**

`SearXNGExternalGateway.discover()` 将 `SearXNGResult` 映射为 Candidate。`SafeHttpGateway.fetch()` 必须：

1. 调用 `resolve_and_validate_url()`。
2. 仅允许 5 次重定向，并对每个重定向地址重新校验。
3. 通过 `httpx.AsyncClient.stream()` 分块读取。
4. 未压缩响应累计超过 `5 * 1024 * 1024` 时抛出 `ResponseTooLargeError`。
5. timeout 使用 connect 5 秒、read 20 秒、总调用边界 30 秒。

在 `pyproject.toml` runtime dependencies 和 `server/requirements.txt` 增加 `beautifulsoup4==4.12.3`。`clean_html(html)` 使用 `BeautifulSoup(html, "html.parser")` 删除 `script/style/nav/footer/header/aside/form`，优先提取 `article`/`main`，按块元素换行并折叠空白。

`TravelFactExtractor` 是 Protocol；`LLMTravelFactExtractor` 延迟创建现有 `LLMExtractionService`，调用 `aextract()` 并返回 `model_dump(mode="json")`。当 `extract_facts=False` 时 Pipeline 使用 `NoopExtractor` 返回空 dict，不初始化 LLM 客户端。

- [ ] **Step 5: Verify and commit**

```powershell
uv sync --group dev
uv run pytest server/tests/unit/collection/test_scoring.py server/tests/unit/collection/test_gateway.py server/tests/unit/collection/test_content_processing.py -v
git add pyproject.toml uv.lock server/requirements.txt server/services/collection server/tests/unit/collection
git commit -m "feat(collection): add safe collection gateway boundaries"
```

---

### Task 7: Implement the Collection Pipeline and URL-Level Retry

**Files:**

- Create: `server/services/collection/item_processor.py`
- Create: `server/services/collection/pipeline.py`
- Create: `server/tests/unit/collection/test_item_processor.py`
- Create: `server/tests/integration/collection/test_pipeline.py`

**Interfaces:**

- Produces: `ItemProcessor.process(item_id, options) -> ItemResult`.
- Produces: `CollectionPipeline.run(task_id) -> CollectionTaskStatus`.
- Consumes: UoW, ExternalGateway, snapshot repository, extractor, scoring and existing content persistence service.

- [ ] **Step 1: Write failing retry, partial-success, and cancellation tests**

使用 fake gateway 验证：

```python
gateway.fetch.side_effect = [TimeoutError(), TimeoutError(), fetched_document]
result = await processor.process(item.id, options)
assert result.status == CollectionTaskItemStatus.SUCCEEDED
assert result.attempt_count == 3
assert fake_sleep.delays[0] == pytest.approx(2, abs=1)
assert fake_sleep.delays[1] == pytest.approx(8, abs=2)

gateway.fetch.side_effect = ExternalRequestError(403)
result = await processor.process(item.id, options)
assert result.status == CollectionTaskItemStatus.FAILED
assert result.attempt_count == 1

status = await pipeline.run(task_with_one_success_and_one_failure.id)
assert status == CollectionTaskStatus.PARTIAL_SUCCESS

await repository.request_cancel(task.id, now)
status = await pipeline.run(task.id)
assert status == CollectionTaskStatus.CANCELLED
assert await count_running_items(task.id) == 0
```

- [ ] **Step 2: Run tests and verify Pipeline is missing**

```powershell
uv run pytest server/tests/unit/collection/test_item_processor.py server/tests/integration/collection/test_pipeline.py -v
```

Expected: FAIL importing Pipeline/ItemProcessor.

- [ ] **Step 3: Implement URL item processing**

`ItemProcessor.process()` 的固定顺序为：

```python
async def process(self, item_id: UUID, options: ItemOptions) -> ItemResult:
    for attempt in range(1, 4):
        if await self._cancel_requested(options.task_id):
            return await self._cancel_item(item_id)
        try:
            document = await self.gateway.fetch(options.url)
            cleaned = clean_document(document)
            structured = await self.extractor.extract(
                cleaned,
                context=f"来源: {redact_url(options.url)}",
            )
            async with self.uow_factory() as uow:
                snapshot = await uow.snapshots.save_version(
                    task_item_id=item_id,
                    raw=document.body,
                    cleaned_text=cleaned,
                    structured_data=structured,
                    content_type=document.content_type,
                    charset=document.charset,
                    collected_at=self.clock.now(),
                )
                await uow.tasks.mark_item_succeeded(item_id, attempt, snapshot.id)
                await uow.events.append(
                    options.task_id, "item_succeeded", options.stage, None,
                    item_id, {"attempt": attempt}
                )
            return ItemResult(CollectionTaskItemStatus.SUCCEEDED, attempt, None)
        except Exception as exc:
            decision = classify_exception(exc)
            if not decision.retryable or attempt == 3:
                return await self._fail_item(item_id, attempt, decision)
            await self.sleep(self.backoff(attempt))
    raise AssertionError("retry loop must return")
```

`backoff(1)` 基于 2 秒、`backoff(2)` 基于 8 秒，随机抖动范围 ±20%；测试注入固定随机源和 fake sleep。任何错误摘要只写稳定中文摘要，不写原始异常或带 query 的 URL。

- [ ] **Step 4: Implement task-level stages and terminal rules**

`CollectionPipeline.run()`：

1. 读取规范化 config，写 `searching` 事件。
2. `searxng_search` 调用 `discover()`；`url_fetch` 直接从输入 URL 生成 Candidate。
3. `batch_import` 从 `sources` 生成任务项，直接调用现有 `collect_content_source`/文章/视频持久化路径，不发起网络请求；`manual` 和 `mcp_crawl` 不属于公开创建 union，不会进入调度器。
4. 规范化/去重并写任务项。
5. 进入 `filtering`，计算候选分数；`>=75` 且在 `max_fetch_items` 内进入采集，`60–74` 保存搜索摘要，`<60` 标记 skipped。
6. 用 `asyncio.Semaphore(min(config.url_concurrency, 5))` 执行 ItemProcessor；创建协程前检查取消标记。`batch_import` 固定并发 1。
7. 每个阶段通过 `stage_progress()` 更新任务并追加事件。
8. 统计成功/失败/跳过数并写入 `statistics`。
9. 全成功或零结果为 `completed`；成功与失败并存为 `partial_success`；全部失败为 `failed`；确认取消为 `cancelled`。

外层捕获任务级异常，将任务转换为 `failed`；不得把一个 item 的异常提升为任务级异常。

- [ ] **Step 5: Run Pipeline tests and commit**

```powershell
uv run pytest server/tests/unit/collection/test_item_processor.py server/tests/integration/collection/test_pipeline.py -v
git add server/services/collection/item_processor.py server/services/collection/pipeline.py server/tests/unit/collection/test_item_processor.py server/tests/integration/collection/test_pipeline.py
git commit -m "feat(collection): execute resumable collection pipeline"
```

Expected: retry次数、取消边界、`partial_success` 和三层快照断言全部通过。

---

### Task 8: Run the Scheduler in FastAPI Lifespan

**Files:**

- Create: `server/services/collection/scheduler.py`
- Modify: `server/app/config.py`
- Modify: `server/app/lifespan.py`
- Modify: `server/services/health_service.py`
- Create: `server/tests/unit/collection/test_scheduler.py`
- Create: `server/tests/integration/collection/test_scheduler_recovery.py`

**Interfaces:**

- Produces: `CollectionScheduler.start()`, `.stop()`, `.run_once()`.
- Produces app state: `app.state.collection_scheduler` and `collection_scheduler_ready`.
- Consumes Pipeline factory and AsyncSession factory.

- [ ] **Step 1: Write failing scheduler lifecycle tests**

单元测试注入 fake repository、pipeline、clock，验证：

```python
await scheduler.start()
assert scheduler.ready is True
await scheduler.run_once()
pipeline.run.assert_awaited_once_with(task.id)
assert repository.claim_calls == [(scheduler.owner_id, clock.now())]

await scheduler.stop()
assert scheduler.ready is False
assert scheduler.background_task.done()
```

恢复集成测试创建一个 stale running 任务和一个心跳仍新鲜的任务，启动 scheduler 后断言只有 stale 任务追加 `task_recovered` 事件并重新执行。

- [ ] **Step 2: Run tests and verify Scheduler is missing**

```powershell
uv run pytest server/tests/unit/collection/test_scheduler.py server/tests/integration/collection/test_scheduler_recovery.py -v
```

Expected: FAIL importing `CollectionScheduler`.

- [ ] **Step 3: Implement scheduler loop and heartbeat**

`scheduler.py` 的核心结构：

```python
class CollectionScheduler:
    def __init__(
        self,
        uow_factory,
        pipeline_factory,
        *,
        poll_seconds: float = 1.0,
        heartbeat_seconds: float = 10.0,
        clock=SystemClock(),
    ) -> None:
        self.owner_id = uuid.uuid4().hex
        self.uow_factory = uow_factory
        self.pipeline_factory = pipeline_factory
        self.poll_seconds = poll_seconds
        self.heartbeat_seconds = heartbeat_seconds
        self.clock = clock
        self.ready = False
        self._stop = asyncio.Event()
        self.background_task: asyncio.Task | None = None

    async def start(self) -> None:
        await self._recover_stale_tasks()
        self.ready = True
        self.background_task = asyncio.create_task(
            self._run_loop(), name="collection-scheduler"
        )

    async def stop(self) -> None:
        self.ready = False
        self._stop.set()
        if self.background_task is not None:
            await self.background_task

    async def run_once(self) -> bool:
        async with self.uow_factory() as uow:
            task = await uow.tasks.claim_next(self.owner_id, self.clock.now())
            if task is not None:
                await uow.events.append(
                    task.id, "task_started", task.stage, task.progress, None,
                    {"lease_owner": self.owner_id},
                )
        if task is None:
            return False
        heartbeat = asyncio.create_task(self._heartbeat(task.id))
        try:
            await self.pipeline_factory().run(task.id)
        finally:
            heartbeat.cancel()
            with suppress(asyncio.CancelledError):
                await heartbeat
        return True
```

`_run_loop()` 一次只调用一个 `run_once()`；无任务时等待 `poll_seconds` 或 stop event。心跳每 10 秒按 task id + owner 更新；更新返回 false 时停止该任务并记录 lease lost，不继续写状态。启动恢复也在一个 UoW 中同时恢复租约并追加 `task_recovered` 事件。

在 `app/config.py` 增加并限制：

```python
COLLECTION_POLL_SECONDS: float = 1.0
COLLECTION_LEASE_SECONDS: int = 30
COLLECTION_HEARTBEAT_SECONDS: int = 10
COLLECTION_STALE_SECONDS: int = 60
COLLECTION_URL_CONCURRENCY: int = 3
COLLECTION_URL_CONCURRENCY_MAX: int = 5
COLLECTION_ALLOWED_PRIVATE_HOSTS: list[str] = []
COLLECTION_SNAPSHOT_CLEANUP_SECONDS: int = 3600
```

- [ ] **Step 4: Wire lifespan and readiness**

在 `app/lifespan.py` 构造默认 gateway、UoW、Pipeline 和 Scheduler；顺序固定为：初始化资源 → `scheduler.start()` → 设置 app state → yield → `scheduler.stop()` → gateway.close() → engine.dispose()。Scheduler 每 3600 秒调用 `snapshots.clear_expired_raw(now, limit=100)`，循环小批量清理直到返回值小于 100；清理失败只记录稳定错误码，不停止任务调度。

M18 的临时 `collection_scheduler_ready=True` 删除，改为 `scheduler.ready`。`health_service.readiness_report()` 保持检查该 app state；调度器初始化或恢复扫描失败时 readiness 返回 503。

- [ ] **Step 5: Verify and commit**

```powershell
uv run pytest server/tests/unit/collection/test_scheduler.py server/tests/integration/collection/test_scheduler_recovery.py server/tests/unit/test_health_api.py -v
git add server/services/collection/scheduler.py server/app/config.py server/app/lifespan.py server/services/health_service.py server/tests/unit/collection/test_scheduler.py server/tests/integration/collection/test_scheduler_recovery.py
git commit -m "feat(collection): run leased scheduler in app lifespan"
```

---

### Task 9: Replace CRUD with Owner-Scoped Async Task APIs

**Files:**

- Create: `server/services/collection/task_service.py`
- Modify: `server/api/v1/collection.py`
- Modify: `server/services/collection_task_service.py`
- Modify: `server/services/search_discovery_service.py`
- Modify: `server/scripts/import_content.py`
- Modify: `web/src/types/index.ts`
- Modify: `web/src/api/index.ts`
- Create: `server/tests/integration/collection/test_task_api.py`

**Interfaces:**

- Produces six non-streaming REST endpoints; Task 10 adds the seventh `/events` transport endpoint.
- Consumes `Idempotency-Key`, authenticated `User`, Repository/UoW.
- Produces `202` for create/cancel/retry and stable `{code,message,details,request_id}` business errors.

- [ ] **Step 1: Write failing owner and HTTP contract tests**

使用 FastAPI dependency override 注入测试用户和测试 session，覆盖：

```python
payload = {
    "task_type": "searxng_search",
    "name": "大理攻略",
    "query": "大理 自驾攻略",
    "platforms": ["zhihu"],
    "max_results": 10,
    "max_fetch_items": 3,
    "extract_facts": False,
}
response = await client.post(
    "/api/v1/collection/tasks",
    headers={"Idempotency-Key": "create-dali"},
    json=payload,
)
assert response.status_code == 202
task_id = response.json()["id"]

repeat = await client.post(
    "/api/v1/collection/tasks",
    headers={"Idempotency-Key": "create-dali"},
    json=payload,
)
assert repeat.json()["id"] == task_id

assert (await other_user_client.get(
    f"/api/v1/collection/tasks/{task_id}"
)).status_code == 404

cancel = await client.post(f"/api/v1/collection/tasks/{task_id}/cancel")
assert cancel.status_code == 202
```

另覆盖列表分页、items 过滤、`failed_items`/`all` 派生重试、相同幂等键不同 body 返回 409。

- [ ] **Step 2: Run tests and verify old API returns 201 or leaks ownership**

```powershell
uv run pytest server/tests/integration/collection/test_task_api.py -v -m integration
```

Expected: FAIL because create returns 201，任务没有 owner 过滤，取消/重试/items endpoints 不存在。

- [ ] **Step 3: Implement application service and stable errors**

`task_service.py` 只编排 UoW，不执行 Pipeline，公开方法固定为：

- `create(owner_id, request, idempotency_key) -> CollectionTaskOut`
- `list(owner_id, filters, page) -> list[CollectionTaskOut]`
- `get(owner_id, task_id) -> CollectionTaskOut`
- `items(owner_id, task_id, filters, page) -> list[CollectionTaskItemOut]`
- `cancel(owner_id, task_id, now) -> CollectionTaskOut`
- `retry(owner_id, task_id, mode, idempotency_key) -> CollectionTaskOut`

定义 `TaskNotFound`、`TaskNotRetryable`、`IdempotencyConflict` 到 HTTP 的映射：404、409、409。异常 handler 返回：

```python
{
    "code": error.code,
    "message": error.message,
    "details": error.details,
    "request_id": request.state.request_id,
}
```

- [ ] **Step 4: Rewrite routes and compatibility entry points**

`server/api/v1/collection.py` 实现：

```text
POST   /tasks
GET    /tasks
GET    /tasks/{task_id}
GET    /tasks/{task_id}/items
POST   /tasks/{task_id}/cancel
POST   /tasks/{task_id}/retry
```

所有查询传入 `user.id`。删除允许客户端写状态的 PATCH。现有 `/discover` 仅把 query 参数映射为 `SearxngTaskCreate` 后调用同一 service，返回 `202` 和 `Deprecation: true` header，不再调用 `discover_as_task()`。

`collection_task_service.py` 保留脚本兼容函数，但只允许 `owner_id=None` 的系统任务并调用 Repository；`search_discovery_service.discover_as_task()` 改为创建任务，不执行发现；`import_content.py` 使用内部 `transition_task()`，不调用任意字段 update。

在 `web/src/types/index.ts` 增加 `partial_success`、`cancelled`、stage、progress、统计和任务项/事件类型；在 `web/src/api/index.ts` 增加 list/detail/items/events/cancel/retry 方法。此任务不改变页面布局。

- [ ] **Step 5: Verify API, Python imports, and Web build**

```powershell
uv run pytest server/tests/integration/collection/test_task_api.py -v -m integration
uv run python -c "from app.main import app; print(app.title)"
npm --prefix web run build
```

Expected: API tests pass; app imports; Web TypeScript/build exits 0.

- [ ] **Step 6: Commit**

```powershell
git add server/api/v1/collection.py server/services/collection/task_service.py server/services/collection_task_service.py server/services/search_discovery_service.py server/scripts/import_content.py server/tests/integration/collection/test_task_api.py web/src/types/index.ts web/src/api/index.ts
git commit -m "feat(collection): expose owner-scoped async task APIs"
```

---

### Task 10: Stream Persistent Events with SSE and JSON Fallback

**Files:**

- Create: `server/services/collection/streaming.py`
- Modify: `server/api/v1/collection.py`
- Create: `server/tests/integration/collection/test_event_stream.py`

**Interfaces:**

- Produces: `encode_sse(event) -> str` and `stream_events(task_id, after, uow_factory, poll_seconds, heartbeat_seconds) -> AsyncIterator[str]`.
- `GET /events` uses `Accept: text/event-stream` for SSE and JSON otherwise.
- Consumes `Last-Event-ID` header or `after` query cursor.

- [ ] **Step 1: Write failing replay and JSON parity tests**

创建三个事件后验证：

```python
json_response = await client.get(
    f"/api/v1/collection/tasks/{task_id}/events",
    params={"after": first_event.id},
    headers={"Accept": "application/json"},
)
assert [e["id"] for e in json_response.json()["items"]] == [second.id, third.id]

async with client.stream(
    "GET",
    f"/api/v1/collection/tasks/{task_id}/events",
    headers={"Accept": "text/event-stream", "Last-Event-ID": str(first_event.id)},
) as response:
    body = await read_until_event_ids(response, count=2)
assert f"id: {second.id}" in body
assert f"id: {third.id}" in body
```

另验证其他用户访问事件返回 404，重复游标不会重复发送旧事件。

- [ ] **Step 2: Run tests and verify content negotiation is absent**

```powershell
uv run pytest server/tests/integration/collection/test_event_stream.py -v -m integration
```

Expected: FAIL because events endpoint only存在于契约或不支持 SSE。

- [ ] **Step 3: Implement the event stream**

`streaming.py`：

```python
def encode_sse(event: CollectionTaskEvent) -> str:
    data = json.dumps(
        CollectionTaskEventOut.model_validate(event).model_dump(mode="json"),
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return f"id: {event.id}\nevent: {event.event_type}\ndata: {data}\n\n"


async def stream_events(
    task_id: UUID,
    after: int,
    uow_factory,
    *,
    poll_seconds: float = 0.5,
    heartbeat_seconds: float = 15.0,
):
    cursor = after
    last_output = monotonic()
    while True:
        async with uow_factory() as uow:
            events = await uow.events.list_after(task_id, cursor, limit=100)
        if events:
            for event in events:
                cursor = event.id
                last_output = monotonic()
                yield encode_sse(event)
                if event.event_type in {
                    "task_completed",
                    "task_partial_success",
                    "task_failed",
                    "task_cancelled",
                }:
                    return
        elif monotonic() - last_output >= heartbeat_seconds:
            last_output = monotonic()
            yield ": heartbeat\n\n"
        await asyncio.sleep(poll_seconds)
```

事件流不使用进程内队列。路由在开始 streaming 前完成 owner 授权，设置 `Cache-Control: no-cache`、`X-Accel-Buffering: no`，并在客户端断开时取消 generator。

- [ ] **Step 4: Implement JSON fallback and verify**

JSON 响应固定为：

```json
{"items": [], "next_cursor": 0}
```

`after` 默认 0、`limit` 最大 500。SSE 优先读取合法整数 `Last-Event-ID`；缺失时使用 `after`。非法游标返回 422。

Run:

```powershell
uv run pytest server/tests/integration/collection/test_event_stream.py -v -m integration
```

Expected: replay、JSON parity、ownership tests 全部通过。

- [ ] **Step 5: Commit**

```powershell
git add server/services/collection/streaming.py server/api/v1/collection.py server/tests/integration/collection/test_event_stream.py
git commit -m "feat(collection): stream resumable task events"
```

---

### Task 11: Add Structured Observability and Deterministic End-to-End Acceptance

**Files:**

- Create: `server/services/collection/logging_context.py`
- Modify: `server/services/collection/pipeline.py`
- Modify: `server/services/collection/item_processor.py`
- Modify: `server/services/collection/scheduler.py`
- Create: `server/tests/fixtures/collection_source_app.py`
- Create: `docker-compose.test.yml`
- Create: `server/tests/e2e/test_collection_task.py`
- Create: `server/tests/unit/collection/test_logging_context.py`
- Modify: `docs/DEVELOPMENT.md`
- Modify: `docs/CHANGELOG.md`

**Interfaces:**

- Produces log fields: `request_id`, `task_id`, `item_id`, `stage`, `event_id`, `lease_owner`, `attempt`, `duration_ms`, `error_code`.
- Produces deterministic Compose E2E with no public network dependency.

- [ ] **Step 1: Write failing log-redaction and E2E assertions**

单元断言日志 context 不包含 URL query、Cookie 或正文：

```python
fields = task_log_fields(
    task_id=task.id,
    item_id=item.id,
    url="https://example.com/a?token=secret",
    error_code="timeout",
)
assert "secret" not in json.dumps(fields)
assert fields["url"] == "https://example.com/a"
```

E2E 测试先通过宿主机 PostgreSQL 创建固定测试用户，并使用 `.env` 中的 `JWT_SECRET_KEY` 生成 JWT：

```python
from jose import jwt
from app.config import settings
from sqlalchemy.engine import make_url
import asyncpg
import uuid


async def ensure_test_user(database_url: str, phone: str, nickname: str):
    url = make_url(database_url)
    conn = await asyncpg.connect(
        user=url.username,
        password=url.password,
        host=url.host,
        port=url.port or 5432,
        database=url.database,
    )
    try:
        existing = await conn.fetchval("SELECT id FROM users WHERE phone=$1", phone)
        if existing is not None:
            return existing
        user_id = uuid.uuid4()
        await conn.execute(
            "INSERT INTO users (id, phone, nickname) VALUES ($1, $2, $3)",
            user_id,
            phone,
            nickname,
        )
        return user_id
    finally:
        await conn.close()

user_id = await ensure_test_user(
    database_url=settings.DATABASE_URL,
    phone="13900000000",
    nickname="E2E",
)
token = jwt.encode(
    {"sub": str(user_id)},
    settings.JWT_SECRET_KEY,
    algorithm=settings.JWT_ALGORITHM,
)
headers = {"Authorization": f"Bearer {token}", "Idempotency-Key": "e2e-url"}
```

随后创建 `url_fetch` 任务，轮询至终态并验证：

```python
assert create.status_code == 202
assert final["status"] == "completed"
assert final["progress"] == 100
assert final["success_items"] == 1
assert items[0]["status"] == "succeeded"
assert [event["event_type"] for event in events][0] == "task_created"
assert events[-1]["event_type"] == "task_completed"
```

- [ ] **Step 2: Run focused tests and verify observability/E2E support is absent**

```powershell
uv run pytest server/tests/unit/collection/test_logging_context.py -v
```

Expected: FAIL importing `logging_context`.

- [ ] **Step 3: Implement structured task logging**

`logging_context.py` 返回只含允许字段的 dict，URL 必须先 `redact_url()`；Pipeline、ItemProcessor、Scheduler 的阶段开始/完成/失败日志使用 `logger.info("collection stage completed", extra={"collection": fields})`。`statistics` 在阶段完成时合并：

```python
{
    "stage_durations_ms": {},
    "discovered": 0,
    "deduplicated": 0,
    "skipped": 0,
    "retries": 0,
    "errors_by_code": {},
    "raw_bytes": 0,
    "cleaned_bytes": 0,
    "structured_bytes": 0,
    "recovery_count": 0,
}
```

不得记录正文、raw payload、Cookie、Authorization 或完整异常 repr。

- [ ] **Step 4: Add the deterministic fixture service and Compose override**

`server/tests/fixtures/collection_source_app.py`：

```python
from fastapi import FastAPI
from fastapi.responses import HTMLResponse

app = FastAPI()


@app.get("/search")
async def search(q: str, format: str = "json") -> dict:
    return {
        "query": q,
        "results": [{
            "title": "大理环洱海固定夹具",
            "url": "http://fixture-source:8090/article",
            "content": "大理古城、喜洲、双廊两日自驾路线。",
            "engine": "fixture",
            "engines": ["fixture"],
            "score": 1.0,
        }],
        "suggestions": [],
        "answers": [],
        "unresponsive_engines": [],
    }


@app.get("/article", response_class=HTMLResponse)
async def article() -> str:
    return "<article><h1>环洱海路线</h1><p>大理古城到喜洲、双廊，建议两天。</p></article>"
```

`docker-compose.test.yml` 增加 `fixture-source`，复用 API build，但使用 `entrypoint: []` 跳过 API 的迁移入口，并运行 `uvicorn tests.fixtures.collection_source_app:app --host 0.0.0.0 --port 8090`。覆盖 API 的 `SEARXNG_URL=http://fixture-source:8090` 和 `COLLECTION_ALLOWED_PRIVATE_HOSTS='["fixture-source"]'`。测试覆盖文件不得修改默认生产 Compose 行为。

- [ ] **Step 5: Run the complete acceptance suite**

```powershell
uv run pytest server/tests/unit -v -m unit
uv run pytest server/tests/integration -v -m integration
npm --prefix web run build
docker compose -f docker-compose.yml -f docker-compose.test.yml up -d --build
uv run pytest server/tests/e2e/test_collection_task.py -v
docker compose -f docker-compose.yml -f docker-compose.test.yml logs api --no-color | Select-String -Pattern "secret|Authorization|Cookie"
```

Expected: all tests/build pass; E2E reaches `completed`; final log scan returns no secret-bearing matches.

- [ ] **Step 6: Document, verify migrations, and commit**

在 `docs/DEVELOPMENT.md` 增加调度器单 worker 约束、SSE 调试、恢复测试和 E2E 命令；在 `docs/CHANGELOG.md` 增加 M19 条目。

```powershell
uv run pytest server/tests -v
docker compose exec api python -m alembic -c alembic.ini current
git diff --check
git add server/services/collection server/tests docker-compose.test.yml docs/DEVELOPMENT.md docs/CHANGELOG.md
git commit -m "test(collection): verify async task center end to end"
```

Expected: pytest zero failures; Alembic current is `20260715_0002`; `git diff --check` exits 0.

---

## M19 Completion Gate

按顺序执行：

```powershell
git status --short
uv lock --check
uv run pytest server/tests/unit -v -m unit
uv run pytest server/tests/integration -v -m integration
npm --prefix web run build
docker compose config
docker compose up -d --build
docker compose ps
uv run pytest server/tests/smoke -v -m smoke
docker compose -f docker-compose.yml -f docker-compose.test.yml up -d --build
uv run pytest server/tests/e2e/test_collection_task.py -v
Invoke-RestMethod http://localhost:8000/health/ready
git diff --check
```

通过标准：

- 创建返回 202，后台任务可完成。
- 全局单任务执行，URL 并发默认 3 且配置无法超过 5。
- 重启恢复、租约互斥、协作取消和派生重试测试通过。
- SSE 与 JSON 事件游标一致，`Last-Event-ID` 可回放。
- 单项失败产生 `partial_success`，不会误报整体失败。
- 三层内容快照持久化，压缩 raw 不超过 2 MB。
- 用户任务隔离和 SSRF 防护测试通过。
- 全量 Python 测试、Web build、Compose smoke 和确定性 E2E 全部通过。
- 日志不包含密钥、Cookie、正文或 URL query。
