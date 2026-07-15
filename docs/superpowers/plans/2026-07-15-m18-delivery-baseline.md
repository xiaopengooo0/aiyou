# M18 Delivery Baseline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 建立可重复启动、迁移、测试和诊断的 API/PostgreSQL/Redis/SearXNG 交付基线。

**Architecture:** FastAPI 作为 Compose 中的正式服务，启动前通过 Alembic 升级数据库；三类健康端点分别表达进程存活、业务就绪和依赖退化。测试分为纯单元测试、真实 PostgreSQL 集成测试和显式启用的 Compose 冒烟测试，公网搜索结果不作为自动化测试事实。

**Tech Stack:** Python 3.12、FastAPI 0.115.6、SQLAlchemy 2.0.36、Alembic 1.14.0、PostgreSQL 15、Redis 7、SearXNG、pytest、pytest-asyncio、Docker Compose。

## Global Constraints

- 实现过程不派生子代理；执行时使用 `superpowers:executing-plans` 在当前会话分批完成。
- `.env`、API Key、Cookie 和真实连接秘密不得提交；只提交 `.env.example`。
- M18 不引入 ARQ、Celery、Crawlab、Crawl4AI 或 MediaCrawler 运行依赖。
- `/health/live` 不访问外部依赖；`/health/ready` 只检查必需条件；`/health/dependencies` 展示退化依赖。
- 自动化测试不得依赖公网搜索结果；SearXNG 搜索内容使用固定 JSON 夹具。
- 迁移必须能从空 PostgreSQL 数据库执行到 head，并能 downgrade base 后再次 upgrade head。
- 每个任务先写失败测试，再写最小实现，再运行该任务的完整验证命令。
- 每个任务单独提交，不混入前端视觉或其他里程碑修改。

---

## File Map

### Create

- `server/requirements-dev.txt`：仅开发和测试依赖。
- `server/tests/conftest.py`：测试环境变量和公共路径设置。
- `server/tests/helpers/postgres.py`：创建、销毁测试数据库并运行 Alembic。
- `server/tests/integration/conftest.py`：每个集成测试的迁移后数据库和 AsyncSession fixture。
- `server/tests/unit/test_project_baseline.py`：Python 版本和测试配置约束。
- `server/tests/integration/test_migrations.py`：真实 PostgreSQL 迁移回归测试。
- `server/services/health_service.py`：依赖探针和 readiness 计算。
- `server/api/health.py`：三个健康端点。
- `server/app/lifespan.py`：应用启动/关闭资源边界。
- `server/tests/unit/test_health_api.py`：健康端点单元测试。
- `server/docker-entrypoint.sh`：容器启动前执行迁移。
- `server/.dockerignore`：阻止 `server/.env` 和本地缓存进入镜像。
- `.gitattributes`：确保 shell 入口脚本在 Windows 工作区仍使用 LF。
- `.env.example`：单仓库配置模板。
- `docs/DEVELOPMENT.md`：本地与 Compose 启动说明。
- `server/tests/smoke/test_compose_contract.py`：Compose 静态契约测试。
- `server/tests/fixtures/searxng_search.json`：确定性 SearXNG 响应。
- `server/tests/integration/test_search_discovery_fixture.py`：固定搜索响应入库测试。
- `server/tests/smoke/test_compose_health.py`：运行中 Compose 依赖探针。

### Modify

- `pyproject.toml`：开发依赖、pytest 配置和 markers。
- `server/Dockerfile`：统一 Python 3.12，安装入口脚本。
- `server/db/migrations/env.py`：迁移读取应用 `DATABASE_URL`。
- `server/app/config.py`：支持根目录 `.env`，增加探针配置。
- `server/app/main.py`：挂载 lifespan 与健康路由。
- `docker-compose.yml`：启用 API、健康检查和容器内连接地址。
- `server/services/searxng_client.py`：允许注入 `httpx` transport。
- `server/services/search_discovery_service.py`：允许注入 SearXNG/LLM 服务。
- `docs/CHANGELOG.md`：记录 M18 基线交付。

---

### Task 1: Align Runtime and Establish the Test Harness

**Files:**

- Modify: `pyproject.toml`
- Modify: `server/Dockerfile`
- Create: `server/requirements-dev.txt`
- Create: `server/tests/conftest.py`
- Create: `server/tests/unit/test_project_baseline.py`

**Interfaces:**

- Produces: `uv run pytest` 测试入口和 `unit`、`integration`、`smoke` markers。
- Produces: Python 3.12 本地/容器一致性，供后续所有任务使用。

- [ ] **Step 1: Add test dependencies and write the failing runtime-alignment test**

在 `pyproject.toml` 增加：

```toml
[dependency-groups]
dev = [
    "asgi-lifespan==2.1.0",
    "pytest==8.3.4",
    "pytest-asyncio==0.25.2",
]

[tool.pytest.ini_options]
testpaths = ["server/tests"]
pythonpath = ["server"]
asyncio_mode = "auto"
markers = [
    "unit: no network or database",
    "integration: requires TEST_DATABASE_URL PostgreSQL server",
    "smoke: requires running Docker Compose services",
]
```

创建 `server/requirements-dev.txt`：

```text
-r requirements.txt
asgi-lifespan==2.1.0
pytest==8.3.4
pytest-asyncio==0.25.2
```

创建 `server/tests/conftest.py`：

```python
from __future__ import annotations

import os

os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret")
os.environ.setdefault("ANTHROPIC_API_KEY", "test-only-key")
os.environ.setdefault("MODEL_ID", "test-model")
os.environ.setdefault("DEBUG", "false")
```

创建 `server/tests/unit/test_project_baseline.py`：

```python
from pathlib import Path
import tomllib

ROOT = Path(__file__).resolve().parents[3]


def test_python_runtime_matches_project_floor() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))
    dockerfile = (ROOT / "server" / "Dockerfile").read_text("utf-8")

    assert project["project"]["requires-python"] == ">=3.12"
    assert dockerfile.startswith("FROM python:3.12-slim\n")
```

- [ ] **Step 2: Sync dependencies and verify the test fails**

Run:

```powershell
uv sync --group dev
uv run pytest server/tests/unit/test_project_baseline.py -v
```

Expected: FAIL because `server/Dockerfile` still starts with `FROM python:3.11-slim`.

- [ ] **Step 3: Make the minimal runtime alignment change**

将 `server/Dockerfile` 第一行改为：

```dockerfile
FROM python:3.12-slim
```

- [ ] **Step 4: Verify the harness and lock file**

Run:

```powershell
uv lock --check
uv run pytest server/tests/unit/test_project_baseline.py -v
```

Expected: both commands exit 0; pytest reports `1 passed`.

- [ ] **Step 5: Commit**

```powershell
git add pyproject.toml uv.lock server/Dockerfile server/requirements-dev.txt server/tests/conftest.py server/tests/unit/test_project_baseline.py
git commit -m "test: establish backend delivery harness"
```

---

### Task 2: Make Database Migrations Rebuildable

**Files:**

- Modify: `server/db/migrations/env.py`
- Create: `server/tests/helpers/__init__.py`
- Create: `server/tests/helpers/postgres.py`
- Create: `server/tests/integration/conftest.py`
- Create: `server/tests/integration/test_migrations.py`

**Interfaces:**

- Consumes: `TEST_DATABASE_URL`, defaulting to `postgresql+asyncpg://postgres:postgres@localhost:5432/aiyou_test`.
- Produces: `temporary_database_url()` fixture helper and `run_alembic(url, *args)`.

- [ ] **Step 1: Write PostgreSQL lifecycle helpers and the failing migration test**

创建空的 `server/tests/helpers/__init__.py`，并创建 `server/tests/helpers/postgres.py`：

```python
from __future__ import annotations

import asyncio
import os
from pathlib import Path
import subprocess
import sys
from collections.abc import Iterator

import asyncpg
from sqlalchemy.engine import make_url

SERVER_DIR = Path(__file__).resolve().parents[2]
DEFAULT_TEST_URL = (
    "postgresql+asyncpg://postgres:postgres@localhost:5432/aiyou_test"
)


def test_database_url() -> str:
    return os.getenv("TEST_DATABASE_URL", DEFAULT_TEST_URL)


async def _recreate_database(database_url: str) -> None:
    url = make_url(database_url)
    database = url.database or "aiyou_test"
    admin = await asyncpg.connect(
        user=url.username,
        password=url.password,
        host=url.host,
        port=url.port or 5432,
        database="postgres",
    )
    try:
        await admin.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
            "WHERE datname = $1 AND pid <> pg_backend_pid()",
            database,
        )
        await admin.execute(f'DROP DATABASE IF EXISTS "{database}"')
        await admin.execute(f'CREATE DATABASE "{database}"')
    finally:
        await admin.close()


def recreate_database(database_url: str) -> None:
    asyncio.run(_recreate_database(database_url))


def run_alembic(database_url: str, *args: str) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["DATABASE_URL"] = database_url
    return subprocess.run(
        [sys.executable, "-m", "alembic", "-c", "alembic.ini", *args],
        cwd=SERVER_DIR,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
```

创建 `server/tests/integration/conftest.py`：

```python
from __future__ import annotations

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from tests.helpers.postgres import recreate_database, run_alembic, test_database_url


@pytest.fixture
def migrated_database_url() -> str:
    url = test_database_url()
    recreate_database(url)
    result = run_alembic(url, "upgrade", "head")
    assert result.returncode == 0, result.stderr
    return url


@pytest_asyncio.fixture
async def db_session(migrated_database_url: str):
    engine = create_async_engine(migrated_database_url, pool_pre_ping=True)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        yield session
    await engine.dispose()


@pytest_asyncio.fixture
async def test_session_factory(migrated_database_url: str):
    engine = create_async_engine(migrated_database_url, pool_pre_ping=True)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    yield factory
    await engine.dispose()
```

创建 `server/tests/integration/test_migrations.py`：

```python
from __future__ import annotations

import asyncio
import asyncpg
import pytest
from sqlalchemy.engine import make_url

from tests.helpers.postgres import recreate_database, run_alembic, test_database_url


async def _current_revision(database_url: str) -> str:
    url = make_url(database_url)
    conn = await asyncpg.connect(
        user=url.username,
        password=url.password,
        host=url.host,
        port=url.port or 5432,
        database=url.database,
    )
    try:
        return await conn.fetchval("SELECT version_num FROM alembic_version")
    finally:
        await conn.close()


@pytest.mark.integration
def test_migrations_rebuild_empty_database() -> None:
    url = test_database_url()
    recreate_database(url)

    first = run_alembic(url, "upgrade", "head")
    assert first.returncode == 0, first.stderr
    assert asyncio.run(_current_revision(url)) == "20260521_0001"

    down = run_alembic(url, "downgrade", "base")
    assert down.returncode == 0, down.stderr

    second = run_alembic(url, "upgrade", "head")
    assert second.returncode == 0, second.stderr
    assert asyncio.run(_current_revision(url)) == "20260521_0001"
```

- [ ] **Step 2: Run the migration test and verify configuration does not honor `DATABASE_URL`**

Run:

```powershell
uv run pytest server/tests/integration/test_migrations.py -v -m integration
```

Expected: FAIL if Alembic uses the hard-coded URL from `server/alembic.ini` instead of the isolated test URL.

- [ ] **Step 3: Bind Alembic to application settings**

在 `server/db/migrations/env.py` 的 imports 和 `config = context.config` 后加入：

```python
from app.config import settings

config = context.config
config.set_main_option(
    "sqlalchemy.url",
    settings.DATABASE_URL.replace("%", "%%"),
)
```

保留文件中唯一一处 `config = context.config`，不要重复赋值。

- [ ] **Step 4: Verify rebuildability**

Run:

```powershell
uv run pytest server/tests/integration/test_migrations.py -v -m integration
```

Expected: `1 passed`; output contains no connection to database `aiyou`.

- [ ] **Step 5: Commit**

```powershell
git add server/db/migrations/env.py server/tests/helpers server/tests/integration/conftest.py server/tests/integration/test_migrations.py
git commit -m "test: verify database migrations from an empty schema"
```

---

### Task 3: Add Layered Health Endpoints

**Files:**

- Create: `server/services/health_service.py`
- Create: `server/api/health.py`
- Create: `server/app/lifespan.py`
- Modify: `server/app/main.py`
- Modify: `server/app/config.py`
- Create: `server/tests/unit/test_health_api.py`

**Interfaces:**

- Produces: `GET /health/live`, `GET /health/ready`, `GET /health/dependencies`.
- Produces: `DependencyStatus(name, status, latency_ms, error_code)` and `readiness_report(app)`.
- M19 extends `app.state.collection_scheduler_ready`; M18 initializes it to `True` so readiness remains stable before the scheduler exists.

- [ ] **Step 1: Write failing endpoint tests**

创建 `server/tests/unit/test_health_api.py`：

```python
from __future__ import annotations

import pytest
from asgi_lifespan import LifespanManager
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.unit
async def test_live_never_calls_dependencies(monkeypatch: pytest.MonkeyPatch) -> None:
    async def forbidden() -> dict:
        raise AssertionError("dependency probe must not run")

    monkeypatch.setattr("api.health.dependency_report", forbidden)
    async with LifespanManager(app):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.unit
async def test_ready_returns_503_for_stale_migration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def not_ready(_app) -> dict:
        return {"status": "not_ready", "checks": {"migrations": "stale"}}

    monkeypatch.setattr("api.health.readiness_report", not_ready)
    async with LifespanManager(app):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.get("/health/ready")

    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"


@pytest.mark.unit
async def test_dependencies_can_report_degraded(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def degraded() -> dict:
        return {
            "status": "degraded",
            "dependencies": {
                "postgres": {"status": "ok", "latency_ms": 2},
                "searxng": {
                    "status": "unavailable",
                    "latency_ms": 50,
                    "error_code": "connect_error",
                },
            },
        }

    monkeypatch.setattr("api.health.dependency_report", degraded)
    async with LifespanManager(app):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.get("/health/dependencies")

    assert response.status_code == 200
    assert response.json()["status"] == "degraded"
```

- [ ] **Step 2: Run tests and verify the routes are missing**

Run:

```powershell
uv run pytest server/tests/unit/test_health_api.py -v
```

Expected: FAIL during import or return 404 because `api.health` and the new routes do not exist.

- [ ] **Step 3: Implement probes and health routing**

创建 `server/services/health_service.py`，实现以下 public API：

```python
from __future__ import annotations

import asyncio
from dataclasses import asdict, dataclass
from time import perf_counter

import httpx
from alembic.config import Config
from alembic.script import ScriptDirectory
from redis.asyncio import from_url as redis_from_url
from sqlalchemy import text

from app.config import settings
from db.session import AsyncSessionLocal


@dataclass(frozen=True)
class DependencyStatus:
    status: str
    latency_ms: int
    error_code: str | None = None


async def _timed(name: str, operation) -> tuple[str, DependencyStatus]:
    started = perf_counter()
    try:
        await operation()
        result = DependencyStatus("ok", round((perf_counter() - started) * 1000))
    except (TimeoutError, asyncio.TimeoutError):
        result = DependencyStatus(
            "unavailable", round((perf_counter() - started) * 1000), "timeout"
        )
    except Exception:
        result = DependencyStatus(
            "unavailable", round((perf_counter() - started) * 1000), "connect_error"
        )
    return name, result


async def _postgres() -> None:
    async with AsyncSessionLocal() as session:
        await session.execute(text("SELECT 1"))


async def _redis() -> None:
    client = redis_from_url(settings.REDIS_URL)
    try:
        await client.ping()
    finally:
        await client.aclose()


async def _searxng() -> None:
    async with httpx.AsyncClient(timeout=settings.HEALTH_TIMEOUT_SECONDS) as client:
        response = await client.get(
            f"{settings.SEARXNG_URL.rstrip('/')}/search",
            params={"q": "health", "format": "json"},
        )
        response.raise_for_status()


async def dependency_report() -> dict:
    pairs = await asyncio.gather(
        _timed("postgres", _postgres),
        _timed("redis", _redis),
        _timed("searxng", _searxng),
    )
    dependencies = {name: asdict(value) for name, value in pairs}
    status = (
        "ok"
        if all(item["status"] == "ok" for item in dependencies.values())
        else "degraded"
    )
    return {"status": status, "dependencies": dependencies}


def expected_migration_head() -> str:
    config = Config(str(settings.SERVER_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(settings.SERVER_DIR / "db/migrations"))
    return ScriptDirectory.from_config(config).get_current_head()


async def current_migration() -> str | None:
    async with AsyncSessionLocal() as session:
        return await session.scalar(text("SELECT version_num FROM alembic_version"))


async def readiness_report(app) -> dict:
    checks = {
        "startup": bool(getattr(app.state, "startup_complete", False)),
        "scheduler": bool(
            getattr(app.state, "collection_scheduler_ready", False)
        ),
    }
    try:
        await _postgres()
        checks["postgres"] = True
        checks["migrations"] = await current_migration() == expected_migration_head()
    except Exception:
        checks["postgres"] = False
        checks["migrations"] = False
    return {
        "status": "ready" if all(checks.values()) else "not_ready",
        "checks": checks,
    }
```

在 `server/app/config.py` 增加路径和探针设置：

```python
    HEALTH_TIMEOUT_SECONDS: float = 3.0
    SERVER_DIR: Path = _SERVER_DIR
```

创建 `server/app/lifespan.py`：

```python
from __future__ import annotations

from contextlib import asynccontextmanager
from fastapi import FastAPI

from db.session import async_engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.startup_complete = True
    app.state.collection_scheduler_ready = True
    try:
        yield
    finally:
        app.state.startup_complete = False
        app.state.collection_scheduler_ready = False
        await async_engine.dispose()
```

创建 `server/api/health.py`：

```python
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from services.health_service import dependency_report, readiness_report

router = APIRouter()


@router.get("/health/live")
async def live() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/ready")
async def ready(request: Request):
    report = await readiness_report(request.app)
    return JSONResponse(report, status_code=200 if report["status"] == "ready" else 503)


@router.get("/health/dependencies")
async def dependencies() -> dict:
    return await dependency_report()
```

修改 `server/app/main.py`：给现有 `FastAPI` 构造调用传入 `lifespan=lifespan`，挂载 `health.router`，删除旧 `/health` 函数。

- [ ] **Step 4: Run focused and full unit tests**

Run:

```powershell
uv run pytest server/tests/unit/test_health_api.py -v
uv run pytest server/tests/unit -v -m unit
```

Expected: all tests pass; `/health/live` test proves no dependency probe ran.

- [ ] **Step 5: Commit**

```powershell
git add server/services/health_service.py server/api/health.py server/app/lifespan.py server/app/main.py server/app/config.py server/tests/unit/test_health_api.py
git commit -m "feat(api): add layered health checks"
```

---

### Task 4: Put the API into Docker Compose

**Files:**

- Modify: `docker-compose.yml`
- Modify: `server/Dockerfile`
- Modify: `server/app/config.py`
- Create: `server/docker-entrypoint.sh`
- Create: `server/.dockerignore`
- Create: `.gitattributes`
- Create: `.env.example`
- Create: `docs/DEVELOPMENT.md`
- Create: `server/tests/smoke/test_compose_contract.py`

**Interfaces:**

- Produces: `docker compose up -d` with `api`, `postgres`, `redis`, `searxng`.
- Produces: API container port `8000`, SearXNG host port `8081`.
- Consumes: root `.env`; Compose overrides container-only hostnames.

- [ ] **Step 1: Write the failing Compose contract test**

创建 `server/tests/smoke/test_compose_contract.py`：

```python
from pathlib import Path
import json
import subprocess
import pytest

ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.smoke
def test_compose_declares_required_services() -> None:
    source = (ROOT / "docker-compose.yml").read_text("utf-8")
    result = subprocess.run(
        ["docker", "compose", "config", "--format", "json"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    config = json.loads(result.stdout)

    assert not source.lstrip().startswith("version:")
    assert {"api", "postgres", "redis", "searxng"} <= set(config["services"])
    assert config["services"]["api"]["healthcheck"]
```

- [ ] **Step 2: Run the contract and verify it fails**

Run:

```powershell
uv run pytest server/tests/smoke/test_compose_contract.py -v -m smoke
```

Expected: FAIL because `version:` exists and the API block is commented out.

- [ ] **Step 3: Implement container configuration**

创建 `server/docker-entrypoint.sh`：

```sh
#!/bin/sh
set -eu

python -m alembic -c alembic.ini upgrade head
exec "$@"
```

在 `server/Dockerfile` 中复制并使用入口脚本：

```dockerfile
COPY docker-entrypoint.sh /usr/local/bin/aiyou-entrypoint
RUN chmod +x /usr/local/bin/aiyou-entrypoint

ENTRYPOINT ["aiyou-entrypoint"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
```

重写 `docker-compose.yml` 的 API 部分，并删除顶层 `version`：

```yaml
services:
  api:
    build:
      context: ./server
      dockerfile: Dockerfile
    container_name: aiyou-api
    restart: unless-stopped
    env_file:
      - ./.env
    environment:
      DATABASE_URL: postgresql+asyncpg://${POSTGRES_USER:-postgres}:${POSTGRES_PASSWORD:-postgres}@postgres:5432/${POSTGRES_DB:-aiyou}
      REDIS_URL: redis://redis:6379/0
      SEARXNG_URL: http://searxng:8080
    ports:
      - "8000:8000"
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
      searxng:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/health/ready', timeout=3)"]
      interval: 10s
      timeout: 5s
      retries: 6
      start_period: 20s
```

保留现有 PostgreSQL、Redis、SearXNG volumes，并给 SearXNG 增加：

```yaml
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8080/healthz', timeout=5)"]
      interval: 10s
      timeout: 6s
      retries: 6
      start_period: 20s
```

创建根目录 `.env.example`，只写安全示例：

```dotenv
POSTGRES_DB=aiyou
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/aiyou
REDIS_URL=redis://localhost:6379/0
SEARXNG_URL=http://localhost:8081
JWT_SECRET_KEY=replace-with-a-long-random-string
ANTHROPIC_API_KEY=
ANTHROPIC_BASE_URL=
MODEL_ID=glm-5.1
AMAP_API_KEY=
QWEATHER_API_KEY=
DEBUG=false
```

创建 `server/.dockerignore`：

```text
.env
__pycache__/
.pytest_cache/
*.pyc
```

创建 `.gitattributes`：

```gitattributes
*.sh text eol=lf
```

修改 `server/app/config.py`，根目录配置优先、旧位置兼容：

```python
_SERVER_DIR = Path(__file__).resolve().parent.parent
_PROJECT_ROOT = _SERVER_DIR.parent

model_config = SettingsConfigDict(
    env_file=(str(_SERVER_DIR / ".env"), str(_PROJECT_ROOT / ".env")),
    env_file_encoding="utf-8",
    extra="ignore",
)
```

在 `docs/DEVELOPMENT.md` 写明：复制 `.env.example` 为 `.env`、运行 `docker compose up -d --build`、查看三个健康端点、执行迁移和测试的准确命令。

- [ ] **Step 4: Verify static and live Compose behavior**

Run:

```powershell
Copy-Item .env.example .env -ErrorAction SilentlyContinue
docker compose config
uv run pytest server/tests/smoke/test_compose_contract.py -v -m smoke
docker compose up -d --build
docker compose ps
Invoke-RestMethod http://localhost:8000/health/live
Invoke-RestMethod http://localhost:8000/health/ready
Invoke-RestMethod http://localhost:8000/health/dependencies
```

Expected: config/test commands exit 0; all four services show healthy; live is `ok`, ready is `ready`, dependencies is `ok` or explicitly `degraded` with named dependency.

- [ ] **Step 5: Commit without `.env`**

```powershell
git status --short
git check-ignore .env
git add docker-compose.yml server/Dockerfile server/docker-entrypoint.sh server/.dockerignore server/app/config.py .env.example .gitattributes docs/DEVELOPMENT.md server/tests/smoke/test_compose_contract.py
git commit -m "build: add API to the Compose delivery baseline"
```

Expected before commit: `.env` is ignored and absent from staged files.

---

### Task 5: Add Deterministic Search and Compose Smoke Tests

**Files:**

- Modify: `server/services/searxng_client.py`
- Modify: `server/services/search_discovery_service.py`
- Create: `server/tests/fixtures/searxng_search.json`
- Create: `server/tests/integration/test_search_discovery_fixture.py`
- Create: `server/tests/smoke/test_compose_health.py`
- Modify: `docs/CHANGELOG.md`

**Interfaces:**

- Produces: `SearXNGAsyncClient` 的 `transport: httpx.AsyncBaseTransport | None` 构造参数。
- Produces: `SearchDiscoveryService` 的 `searxng` 与 `llm` 可注入构造参数。
- Consumes: M18 PostgreSQL helper and running Compose stack.

- [ ] **Step 1: Add a fixed SearXNG response and failing integration test**

创建 `server/tests/fixtures/searxng_search.json`：

```json
{
  "query": "大理 自驾攻略",
  "number_of_results": 1,
  "results": [
    {
      "title": "大理环洱海自驾路线",
      "url": "https://example.com/dali-road-trip",
      "content": "从大理古城出发，途经喜洲、双廊和挖色，建议两天完成。",
      "engine": "fixture",
      "engines": ["fixture"],
      "score": 1.0,
      "category": "general",
      "publishedDate": "2026-07-01"
    }
  ],
  "suggestions": [],
  "answers": [],
  "unresponsive_engines": []
}
```

创建 `server/tests/integration/test_search_discovery_fixture.py`，使用 `httpx.MockTransport` 返回该 JSON，并调用：

```python
service = SearchDiscoveryService(searxng=client, llm=None)
stats = await service.discover_and_collect(
    query="大理 自驾攻略",
    platforms=["zhihu"],
    max_results_per_platform=1,
    extract_facts=False,
    db=session,
)
assert stats == {"sources_created": 1, "facts_extracted": 0, "errors": 0}
assert await get_content_source_by_url(
    "https://example.com/dali-road-trip", session
) is not None
```

测试必须通过 M18 PostgreSQL helper 重建数据库并执行 `alembic upgrade head`，不得连接开发库。

- [ ] **Step 2: Run the integration test and verify dependency injection is missing**

Run:

```powershell
uv run pytest server/tests/integration/test_search_discovery_fixture.py -v -m integration
```

Expected: FAIL because `SearXNGAsyncClient` 不接受 `transport`，且 `SearchDiscoveryService` 不接受 `searxng`/`llm`。

- [ ] **Step 3: Implement narrow dependency injection seams**

修改 `server/services/searxng_client.py`：

```python
def __init__(
    self,
    base_url: str = "http://localhost:8081",
    timeout: float = 15.0,
    default_language: str = "zh-CN",
    transport: httpx.AsyncBaseTransport | None = None,
) -> None:
    self.base_url = base_url.rstrip("/")
    self.default_language = default_language
    self._client = None
    self._timeout = timeout
    self._transport = transport
```

并在 `_ensure_client()` 创建 `httpx.AsyncClient` 时传入 `transport=self._transport`。

修改 `server/services/search_discovery_service.py`：

```python
def __init__(
    self,
    searxng_url: str = "http://localhost:8081",
    *,
    searxng: SearXNGAsyncClient | None = None,
    llm: LLMExtractionService | None = None,
) -> None:
    self.searxng = searxng or SearXNGAsyncClient(base_url=searxng_url)
    self.llm = llm or LLMExtractionService()
```

测试使用 `extract_facts=False`，因此不会调用外部 LLM；生产路径仍保持现有默认提取行为。

- [ ] **Step 4: Add and run live Compose smoke checks**

创建 `server/tests/smoke/test_compose_health.py`：

```python
import httpx
import pytest


@pytest.mark.smoke
def test_compose_services_are_healthy() -> None:
    with httpx.Client(timeout=10) as client:
        live = client.get("http://localhost:8000/health/live")
        ready = client.get("http://localhost:8000/health/ready")
        dependencies = client.get("http://localhost:8000/health/dependencies")

    assert live.status_code == 200
    assert ready.status_code == 200, ready.text
    assert dependencies.status_code == 200
    assert set(dependencies.json()["dependencies"]) == {
        "postgres",
        "redis",
        "searxng",
    }
```

Run:

```powershell
uv run pytest server/tests/integration/test_search_discovery_fixture.py -v -m integration
uv run pytest server/tests/smoke/test_compose_health.py -v -m smoke
uv run pytest server/tests -v
docker compose config
```

Expected: all pytest commands pass; the full run collects more than zero tests; Compose config exits 0.

- [ ] **Step 5: Update changelog and commit**

在 `docs/CHANGELOG.md` 增加 M18 条目：测试基线、迁移恢复、健康端点、API Compose、确定性搜索夹具。

```powershell
git add server/services/searxng_client.py server/services/search_discovery_service.py server/tests/fixtures server/tests/integration/test_search_discovery_fixture.py server/tests/smoke/test_compose_health.py docs/CHANGELOG.md
git commit -m "test: add deterministic collection smoke coverage"
```

---

## M18 Completion Gate

依次运行，任何一步失败都不得开始 M19：

```powershell
git status --short
uv lock --check
uv run pytest server/tests/unit -v -m unit
uv run pytest server/tests/integration -v -m integration
docker compose config
docker compose up -d --build
docker compose ps
uv run pytest server/tests/smoke -v -m smoke
Invoke-RestMethod http://localhost:8000/health/live
Invoke-RestMethod http://localhost:8000/health/ready
Invoke-RestMethod http://localhost:8000/health/dependencies
```

通过标准：测试零失败；四个 Compose 服务健康；空库迁移重建成功；`.env` 被忽略；健康响应不包含密码、令牌或完整连接串。
