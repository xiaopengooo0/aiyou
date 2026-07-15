# 爱游 M18/M19 信息采集基础设计

> 日期：2026-07-15
> 状态：待书面审阅
> 范围：M18 交付基线、M19 异步采集任务中心

## 1. 背景与目标

爱游已经具备 `CollectionTask` 基础模型、采集任务 CRUD、SearXNG 异步客户端，以及小红书、知乎、Bilibili 的公开搜索适配器。当前主要缺口不是“能否发起一次搜索”，而是耗时采集任务缺少可靠的执行、恢复、观测和结果分层能力。

本设计完成两个连续里程碑：

- M18 建立可重复交付的运行、迁移、测试和健康检查基线。
- M19 将同步或松散的采集调用升级为可持久化、可恢复、可取消、可重试的异步任务中心。

M19 采用 FastAPI lifespan 内的单进程异步调度器。PostgreSQL 是任务状态、租约、事件和内容快照的事实源。Redis 保留为现有基础设施，但不作为 M19 的任务队列。所有边界须允许后续将执行器迁移为多 Worker，而不改变外部 API 和核心状态模型。

## 2. 设计原则

1. API 请求不等待完整采集结束；创建任务返回 `202 Accepted`。
2. 任务级状态、URL 级状态和进度事件全部持久化。
3. 搜索发现、网页采集、内容清洗、结构化提取与持久化互相解耦。
4. 单条 URL 失败不立即中止整个任务。
5. 重启后从数据库状态恢复，不依赖进程内内存重建事实。
6. SSE 与轮询读取同一个事件事实源。
7. MVP 控制规模：全局一次执行一个任务，任务内 URL 并发默认 3、最大 5。
8. 第三方平台采集实现不得渗透到核心业务模型。

## 3. 范围边界

### 3.1 M18 范围

- 恢复并整理后端测试目录和测试配置。
- 将数据库迁移脚本纳入版本管理，确保空库可重建。
- 将 API 纳入 Docker Compose。
- 提供 `/health/live`、`/health/ready`、`/health/dependencies`。
- 固化 `.env.example`、启动说明和数据库迁移说明。
- 移除 Compose 废弃的 `version` 字段并收敛 SearXNG 配置告警。
- 建立 API、PostgreSQL、Redis、SearXNG 的连通性冒烟测试。
- 建立不依赖公网搜索结果的确定性采集测试夹具。

### 3.2 M19 范围

- 扩展任务模型并新增任务项、事件和内容快照表。
- 实现基于 PostgreSQL 租约的单进程调度器。
- 实现搜索、过滤、采集、清洗、提取、评分和持久化流水线边界。
- 实现任务创建、列表、详情、任务项、事件、取消和重试 API。
- 实现 SSE 实时进度与 3–5 秒轮询兜底。
- 实现重启恢复、协作式取消、派生任务重试和幂等创建。
- 建立单元测试、PostgreSQL 集成测试与 Compose 冒烟测试。

### 3.3 不在本设计范围

- ARQ、Celery、Crawlab 或多 Worker 部署。
- Crawl4AI、MediaCrawler 的具体部署、鉴权和字段映射。
- M21 采集任务中心的完整前端页面。
- M22 内容交叉验证和正式证据评分闭环。
- 代理池、验证码绕过、大规模并发和持续平台抓取。

开源采集能力采用决策级选型：SearXNG 用于发现，Crawl4AI 作为后续默认公开网页深采候选，MediaCrawler 仅作为本地研究环境可选适配器。详细接入在 M20 单独设计。

## 4. 总体架构

```text
Collection API
  ├─ 创建、查询、取消、重试任务
  └─ 读取任务事件（SSE / JSON）
             │
             ▼
PostgreSQL（任务、任务项、租约、事件、快照）
             │
             ▼
CollectionScheduler（FastAPI lifespan 单例）
             │
             ▼
CollectionPipeline
  搜索 → 去重/预评分 → 采集 → 清洗 → 提取 → 评分 → 持久化
             │
             ├─ ExternalGateway（SearXNG / HTTP；M20 扩展）
             ├─ TaskRepository
             ├─ TaskEventStore
             └─ ContentSnapshotRepository
```

### 4.1 Collection API

只负责参数校验、授权、写入任务、读取状态以及设置取消或重试意图。API 不直接运行长任务，不持有进度事实。

### 4.2 CollectionScheduler

在 FastAPI lifespan 中创建一个调度器实例。实例启动时生成唯一 `lease_owner`，循环从 PostgreSQL 领取可执行任务。M19 部署约束为单个 Uvicorn worker；即使如此仍使用数据库租约，以验证未来多 Worker 所需的领取语义。

### 4.3 CollectionPipeline

流水线按稳定阶段执行：

```text
searching → filtering → crawling → cleaning → extracting → scoring → persisting
```

每个阶段只依赖明确输入和 Repository/Gateway 接口。阶段切换、统计更新和对应事件写入必须在同一数据库事务中提交，避免状态与事件不一致。

### 4.4 Repository 边界

- `TaskRepository`：任务、任务项、租约、心跳、统计和幂等键。
- `TaskEventStore`：追加事件、读取游标、SSE 续传。
- `ContentSnapshotRepository`：保存原始、清洗和结构化三层内容版本。
- `ExternalGateway`：封装 SearXNG、基础 HTTP 获取及未来深采实现。

业务服务不得直接依赖第三方采集响应格式。

## 5. 状态模型

### 5.1 任务状态

```text
pending
  └─ running
       ├─ completed
       ├─ partial_success
       ├─ failed
       └─ cancelled
```

- `pending`：任务已持久化，尚未领取。
- `running`：调度器已领取且租约有效。
- `completed`：流水线正常结束，所有可处理任务项成功；搜索无结果也视为正常完成，成功数为 0。
- `partial_success`：至少一个任务项成功，且至少一个任务项终态失败。
- `failed`：发生任务级致命错误，或所有明确输入/已发现任务项均失败。
- `cancelled`：取消请求已被调度器确认，且不再调度新工作。

终态不可原地重新运行。重试必须创建派生任务。

### 5.2 任务阶段

任务 `stage` 使用：

```text
searching | filtering | crawling | cleaning | extracting | scoring | persisting
```

进度为单调不下降的 0–100 整数，采用阶段权重：

| 阶段 | 进度区间 |
|---|---:|
| searching | 0–10 |
| filtering | 10–20 |
| crawling | 20–55 |
| cleaning | 55–65 |
| extracting | 65–80 |
| scoring | 80–90 |
| persisting | 90–100 |

区间内部进度依据当前阶段已处理任务项比例计算。`completed`、`partial_success` 和 `failed` 写入 100；`cancelled` 保留最后实际进度。

### 5.3 任务项状态

任务项保存自身 `stage` 和状态：

```text
pending | running | succeeded | failed | skipped | cancelled
```

`failed` 必须保存稳定错误码、用户可读摘要、尝试次数和最后失败时间。`skipped` 用于低于预评分阈值、重复 URL 或明确不支持的内容。

## 6. 数据模型

### 6.1 扩展 `collection_tasks`

保留现有字段，并增加：

- `owner_id`：可空的用户外键；新建用户任务必须填写
- `stage`
- `progress`
- `total_items`
- `processed_items`
- `success_items`
- `failed_items`
- `heartbeat_at`
- `lease_owner`
- `lease_expires_at`
- `cancel_requested_at`
- `idempotency_key`
- `parent_task_id`
- `retry_mode`
- `event_cursor`
- `statistics` JSONB
- `finished_at`

迁移将现有 `completed_at` 重命名为 `finished_at`，模型和 API 不保留两个同义字段。`config` 继续使用 JSONB，但 API 层按 `task_type` 使用 Pydantic 判别联合模型验证后再写入规范化配置。

历史任务因为无法可靠推断创建者，迁移后 `owner_id` 保持空值并视为系统历史任务，不向普通用户列表或详情接口返回。新任务从当前认证用户写入 `owner_id`，所有读取、取消和重试查询都必须同时过滤该字段。

幂等键按“用户 + 幂等键”建立唯一约束。相同键和相同规范化请求返回原任务；相同键但请求内容不同返回 `409 Conflict`。

### 6.2 `collection_task_items`

核心字段：

- `id`、`task_id`
- `source_url`、`normalized_url`、`source_platform`
- `status`、`stage`
- `search_rank`、`candidate_score`
- `attempt_count`、`next_attempt_at`
- `error_code`、`error_summary`
- `content_source_id`
- `started_at`、`finished_at`、`heartbeat_at`
- `created_at`、`updated_at`

同一任务内 `normalized_url` 唯一。URL 规范化移除 fragment、标准化 host/默认端口，并仅移除明确列入规则的跟踪参数，不盲目删除可能影响资源身份的查询参数。

### 6.3 `collection_task_events`

事件表为追加写入：

- `id`：全局递增游标，同时作为 SSE `id`
- `task_id`
- `event_type`
- `stage`
- `progress`
- `item_id`（可空）
- `payload` JSONB
- `created_at`

任务状态变更与事件追加在同一事务中完成。`collection_tasks.event_cursor` 保存该任务最新事件 ID，用于快速判断客户端是否落后。

### 6.4 `content_snapshots`

每个任务项可产生多个版本，每个版本包含三层内容：

- `raw_payload`：压缩后的原始响应或必要响应片段。
- `cleaned_text`：去除导航、脚本和模板噪音后的正文。
- `structured_data` JSONB：旅行事实和后续入库字段。

同时保存 `content_type`、`charset`、`compression`、`content_hash`、原始大小、压缩大小、版本号、采集时间和过期时间。

原始快照直接存 PostgreSQL。压缩后单条上限 2 MB；第一次压缩超限时按确定性大小上限截断原始响应并重新压缩，同时写入 `raw_truncated = true`。若仍然超限，则不保存原始层并记录不可重试警告 `raw_snapshot_too_large`，但继续处理清洗正文和结构化结果；只要必需结果成功，该警告不把任务项判为失败。原始快照默认保留 30 天，清洗正文和结构化结果跟随正式内容生命周期。M19 不自动删除任务和事件记录。

## 7. 调度、租约与恢复

### 7.1 领取任务

调度器使用 `SELECT ... FOR UPDATE SKIP LOCKED` 领取最早的可执行任务，原子写入：

- `status = running`
- `lease_owner`
- `lease_expires_at = now + 30s`
- `heartbeat_at = now`
- 首次运行时写入 `started_at`

全局执行并发为 1。领取循环只在当前任务结束后领取下一任务。

### 7.2 心跳与中断判断

- 租约时长：30 秒。
- 心跳间隔：10 秒。
- 同时满足租约过期且心跳超过 60 秒未更新，才判定为中断任务。

该双条件降低短暂停顿导致重复领取的概率。

### 7.3 重启恢复

服务启动时：

1. 扫描 `pending` 任务并进入正常领取队列。
2. 将符合中断条件的 `running` 任务恢复为可领取状态。
3. 保留已经成功的任务项和内容快照。
4. 从第一个未完成任务项/阶段继续，所有持久化操作使用唯一约束和内容哈希保证幂等。
5. 追加 `task_recovered` 事件并增加恢复计数。

### 7.4 URL 并发

任务内使用 `asyncio.Semaphore` 控制并发，默认 3、配置最大值 5。外部请求必须设置连接、读取和总时限；不得创建无界协程集合。

## 8. 取消、重试与错误分类

### 8.1 取消

取消接口只写入 `cancel_requested_at` 并返回 `202`。调度器在阶段边界、外部请求前和批次间检查取消标记：

- 不再调度新的任务项。
- 正在执行的外部调用在当前超时边界内结束。
- 未开始任务项标记为 `cancelled`。
- 任务最终标记为 `cancelled` 并写入事件。

终态任务上的取消请求为幂等操作，直接返回当前任务状态。

### 8.2 自动重试

URL 级可重试错误最多自动重试 2 次。退避约为 2 秒、8 秒，并加入随机抖动。可重试错误包括：

- 连接失败和超时
- HTTP 429
- HTTP 5xx
- 临时上游不可用

不可自动重试错误包括：

- 无效或不安全 URL
- HTTP 401/403 与明确需要登录
- robots/访问策略拒绝
- 原始内容无法在安全大小限制内处理
- 不支持的内容类型
- 解析规则确定性失败

### 8.3 用户触发重试

重试接口创建新的派生任务，不修改原任务。支持：

- `failed_items`：只复制失败任务项。
- `all`：复制原任务的完整规范化输入。

派生任务保存 `parent_task_id` 和 `retry_mode`。重试创建也支持幂等键。

## 9. API 契约

```text
POST   /api/v1/collection/tasks
GET    /api/v1/collection/tasks
GET    /api/v1/collection/tasks/{task_id}
GET    /api/v1/collection/tasks/{task_id}/items
GET    /api/v1/collection/tasks/{task_id}/events
POST   /api/v1/collection/tasks/{task_id}/cancel
POST   /api/v1/collection/tasks/{task_id}/retry
```

### 9.1 创建任务

- 接受 `Idempotency-Key` 请求头。
- 请求体按 `task_type` 验证，规范化后写入 `config`。
- 返回 `202 Accepted`、任务摘要和详情/事件链接。
- 创建事务同时写入 `task_created` 事件。

现有同步 `POST /api/v1/collection/discover` 在 M19 改为兼容入口：只创建 `searxng_search` 任务并返回 `202`，不再在请求周期中执行搜索和 LLM 提取。前端完成迁移后再移除该兼容入口。

现有 `PATCH /api/v1/collection/tasks/{task_id}` 不再允许客户端写入 `status`、阶段、统计或执行时间；任务执行状态只能由调度器和 Repository 状态转换方法修改。

### 9.2 查询

- 任务列表支持状态、类型、父任务和创建时间过滤，使用游标或页码分页。
- 任务详情返回阶段、进度、统计、租约是否新鲜以及父子任务关系。
- 任务项接口支持状态、阶段和平台过滤。

所有接口按任务所有者授权，不允许通过 UUID 枚举读取其他用户任务。

### 9.3 事件与 SSE

`GET /events` 通过内容协商提供两种读取方式：

- `Accept: text/event-stream`：建立 SSE。
- `Accept: application/json`：返回事件分页，供 3–5 秒轮询兜底。

SSE 支持 `Last-Event-ID`。服务先回放游标之后的持久化事件，再订阅新事件；空闲 15 秒发送注释心跳。客户端重复收到事件时以事件 ID 去重。

SSE 仅是传输通道，不保存独立于数据库的状态。进程重启后仍能从事件表续传。

### 9.4 错误响应

业务错误统一返回：

```json
{
  "code": "task_not_retryable",
  "message": "当前任务没有可重试的失败项",
  "details": {},
  "request_id": "..."
}
```

响应与持久化错误只包含稳定错误码和脱敏摘要，不返回异常堆栈、Cookie、API Key 或完整敏感 URL。

## 10. 健康检查

### 10.1 `/health/live`

只判断 API 进程和事件循环可响应，不访问外部依赖。成功返回 200。

### 10.2 `/health/ready`

判断 API 是否可安全接收业务请求：

- PostgreSQL 可连接。
- 数据库迁移版本与应用期望一致。
- CollectionScheduler 已完成初始化。

任一必需条件失败返回 503。Redis、SearXNG 或可选采集器故障不阻止 API 提供查询能力，因此不作为 readiness 的硬失败条件。

### 10.3 `/health/dependencies`

分别报告 PostgreSQL、Redis、SearXNG，以及已配置的可选采集服务状态、耗时和最后错误码。输出不得包含连接串密码或令牌。依赖部分失败时端点仍返回结构化结果，并使用 `degraded` 总状态。

## 11. 安全与隐私

- 只允许 `http` 和 `https` URL。
- URL 获取前执行 DNS/IP 校验，默认拒绝 loopback、私网、链路本地、云元数据地址和非 HTTP 协议，防止 SSRF。
- 本地开发需要访问 Compose 服务时使用显式 host allowlist，不全局关闭 SSRF 防护。
- 限制重定向次数、响应大小、压缩膨胀比例和请求总时限。
- 日志中的 URL 默认去除 query 和 fragment；确需诊断时只记录散列或脱敏白名单参数。
- Cookie、登录态和 API Key 不写入任务配置、事件、快照或错误信息。
- 原始快照可能包含个人信息，默认仅限本地研究环境并按 30 天清理。
- MediaCrawler 许可证和登录态治理推迟到 M20；其不可用不影响 M18/M19 readiness。

## 12. 可观测性

### 12.1 结构化日志

任务相关日志统一包含：

- `request_id`
- `task_id`
- `item_id`
- `stage`
- `event_id`
- `lease_owner`
- `attempt`
- `duration_ms`
- `error_code`

生产日志不记录正文、原始快照或秘密值。

### 12.2 持久化统计

`collection_tasks.statistics` 保存：

- 各阶段耗时
- 搜索候选数、去重数和跳过数
- 成功、失败及重试次数
- 各稳定错误码计数
- 原始、清洗和结构化内容大小
- 恢复次数和 SSE 最新游标

M19 不额外引入 Prometheus。后续可从稳定统计和结构化日志增加指标导出，不改变流水线接口。

## 13. 测试设计

### 13.1 单元测试

使用内存 fake 或 mock gateway，覆盖：

- 状态转换和非法转换
- 阶段权重与进度单调性
- URL 规范化和去重
- 错误分类、退避和最大重试次数
- 取消边界
- 任务终态判定
- SSE 事件格式和游标去重
- SSRF 地址判定与响应大小限制

单元测试不得访问公网。

### 13.2 PostgreSQL 集成测试

使用真实 PostgreSQL，覆盖：

- 迁移从空库升级成功
- 幂等键唯一约束和冲突语义
- `FOR UPDATE SKIP LOCKED` 领取互斥
- 租约、心跳和中断恢复
- 状态与事件同事务提交
- `Last-Event-ID` 回放顺序
- 派生任务重试关系
- 快照 2 MB 上限和过期时间

每个测试使用独立 schema 或事务隔离，禁止依赖开发库历史数据。

### 13.3 Compose 冒烟测试

分为两类：

1. 依赖连通性：API、PostgreSQL、Redis 和 SearXNG 健康检查。
2. 确定性全链路：使用固定 SearXNG/HTTP 响应夹具创建任务，等待终态，验证任务项、事件和三层内容快照。

公网搜索只作为手动探针，不作为 CI 通过条件。

## 14. M18 验收标准

- `docker compose up -d` 后 PostgreSQL、Redis、SearXNG 和 API 达到预期健康状态。
- 三个健康端点语义与状态码正确，且不会泄露秘密。
- 空数据库可仅通过版本化迁移重建。
- pytest 能收集并通过实际测试，而不是零测试退出。
- 确定性搜索夹具可通过现有发现链路写入至少一个内容来源。
- `.env.example` 和启动文档覆盖所有必需配置，真实 `.env` 继续被 Git 忽略。

预计周期：3–4 个工作日。

## 15. M19 验收标准

- 创建任务立即返回 `202`，任务在后台完成。
- 全局只运行一个任务，单任务 URL 并发默认 3 且无法配置超过 5。
- 任务和任务项状态可查询；进程重启后未完成任务可恢复。
- 状态、统计和事件保持一致，SSE 断线后可用 `Last-Event-ID` 续传。
- SSE 不可用时，JSON 事件轮询能获得同样的事实。
- 取消不会调度新任务项；失败项和完整任务均可创建派生重试任务。
- 单 URL 失败时任务可进入 `partial_success`，不会误报整体失败。
- 自动重试严格执行错误分类、次数上限和退避。
- 原始快照、清洗正文和结构化结果按三层模型持久化。
- 单元、PostgreSQL 集成和 Compose 冒烟测试全部通过。

预计周期：5–7 个工作日。

## 16. 实施顺序

1. M18：测试骨架与迁移恢复。
2. M18：健康检查、配置与 API Compose。
3. M18：依赖探针和确定性冒烟测试。
4. M19：数据库模型、迁移和 Repository。
5. M19：调度器、租约、恢复和流水线骨架。
6. M19：任务 API、取消、重试和幂等。
7. M19：事件存储、SSE 与轮询。
8. M19：三层内容快照、安全限制和全链路验收。

详细到文件、测试用例和提交粒度的实施计划在本规格获得书面确认后单独生成。
