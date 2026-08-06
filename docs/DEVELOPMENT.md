# 爱游本地开发说明

## 1. 当前开发模式

当前优先开发 Server 与 Web，二者均作为本机进程运行，不在 Docker 中构建或部署。

Docker Compose 只负责三个基础依赖：

- PostgreSQL 15；
- Redis 7；
- SearXNG。

HarmonyOS 客户端暂缓。仓库中的 Server/Web Dockerfile 仅作为后续交付资产保留，不属于当前本地启动流程。

## 2. 启动基础依赖

在仓库根目录执行：

```powershell
Copy-Item .env.example .env
docker compose up -d
docker compose ps
```

依赖端口：

- PostgreSQL：`localhost:5432`
- Redis：`localhost:6379`
- SearXNG：http://localhost:8081/

此时 8000 和 5173 端口不会由 Docker 占用。

## 3. 启动本地 Server

需要 Python 3.12。首次运行：

```powershell
Copy-Item server\.env.example server\.env
uv sync --frozen --group dev
Push-Location server
uv run python -m alembic -c alembic.ini upgrade head
Pop-Location
```

从仓库根目录启动：

```powershell
uv run uvicorn --app-dir server app.main:app --reload --port 8000
```

也可以从 Server 目录启动：

```powershell
Set-Location server
uv run uvicorn app.main:app --reload --port 8000
```

不要从仓库根目录直接执行 `uvicorn app.main:app`，否则会出现 `ModuleNotFoundError: No module named 'app'`。

`server/.env.example` 默认启用 `COLLECTION_WORKER_ENABLED=true`。本地 API 启动后，采集 Worker 会在同一进程中运行，并通过 PostgreSQL 租约领取任务；关闭 API 时会先停止 Worker。只调试普通 API、不希望执行外部采集时，将该变量设为 `false`。

需要把 Worker 与 API 分开排障时，先在 API 环境关闭上述开关，再从 `server` 目录单独启动：

```powershell
uv run python -m workflows.collection_worker
```

### PyCharm 调试配置

推荐新建 Python Run/Debug Configuration：

- Run kind：`Module name`
- Module name：`uvicorn`
- Parameters：`app.main:app --reload --port 8000`
- Working directory：`$PROJECT_DIR$/server`
- Python interpreter：`$PROJECT_DIR$/.venv/Scripts/python.exe`

也可以直接把 Script path 设置为 `$PROJECT_DIR$/server/app/main.py`；入口文件已兼容这种模式。若 PyCharm 仍使用旧缓存，将 `server` 目录标记为 Sources Root 后重新运行。

服务入口：

- API：http://localhost:8000/
- 健康检查：http://localhost:8000/health/ready

## 4. 启动本地 Web

另开一个终端：

```powershell
Set-Location web
Copy-Item .env.example .env.local
npm ci
npm run dev
```

Web 地址：http://localhost:5173/。Vite 会把 `/api` 和 WebSocket 请求代理到 `http://127.0.0.1:8000`。

### 高德地图配置

行程详情地图使用的是浏览器端 **高德 JS API 2.0**，需要在高德开放平台创建“Web端（JS API）”应用，并在 `web/.env.local` 中配置：

```dotenv
VITE_AMAP_KEY=你的_JS_API_Key
VITE_AMAP_SECURITY_CODE=对应的安全密钥
```

本地调试时应允许 `http://localhost:5173`（以及实际访问使用的 `127.0.0.1` 地址）。修改环境变量后必须重启 Vite。

服务端 `server/.env` 中的 `AMAP_API_KEY` 用于地理编码、POI 和路线规划等 Web 服务 REST API。它与前端 JS API Key 是两套配置，不能因为服务端 Key 可用就认为前端地图也已配置。Vite 默认只读取 `web` 目录下的 `.env*`，不会自动读取仓库根目录或 `server/.env`。

## 5. 数据库迁移

```powershell
Set-Location server
uv run python -m alembic -c alembic.ini upgrade head
uv run python -m alembic -c alembic.ini current
```

新的空数据库可仅依赖 Alembic 建立全部表。已经使用 `deploy/init.sql` 创建且没有 Alembic 版本记录的旧数据库，不要直接执行首条迁移；应先备份并确认实际 Schema，再执行：

```powershell
uv run python -m alembic -c alembic.ini stamp 20260521_0001
uv run python -m alembic -c alembic.ini upgrade head
```

`stamp` 只登记版本，不修改 Schema，执行前必须核对旧库已包含对应表和枚举。

## 6. 测试

不依赖外部服务的测试：

```powershell
uv run pytest server/tests -m "not integration and not smoke" -v
```

迁移回归测试会执行 `downgrade base`，只能使用专用、可清空的测试数据库：

```powershell
$env:TEST_DATABASE_URL='postgresql+asyncpg://postgres:postgres@localhost:5432/aiyou_migration_test'
uv run pytest server/tests/integration/test_migrations.py -v -m integration
```

本地 Server 和 Web 都启动后运行冒烟测试：

```powershell
$env:RUN_LOCAL_SMOKE='1'
uv run pytest server/tests/smoke/test_local_stack_health.py -v -m smoke
```

## 7. 健康检查

- `/health/live`：Server 进程存活，不访问外部依赖。
- `/health/ready`：PostgreSQL、Redis、SearXNG 全部健康时返回 200。
- `/health/dependencies`：返回分项状态和延迟，不返回密码、Token 或完整连接串。

## 8. 常见排障

检查 Docker 基础依赖：

```powershell
docker compose ps
docker compose logs postgres redis searxng --tail 100
```

检查本地端口：

```powershell
Get-NetTCPConnection -LocalPort 8000,5173 -State Listen -ErrorAction SilentlyContinue
```

检查 Server 导入与迁移：

```powershell
uv run python -c "import sys; sys.path.insert(0, 'server'); from app.main import app; print(app.title)"
Push-Location server
uv run python -m alembic -c alembic.ini current
Pop-Location
```
