# 爱游 Server + Web 优化设计

> 日期：2026-08-05
> 状态：实施基线
> 范围：Server、Web、数据采集、Agent Harness、部署与可观测性
> 暂缓：HarmonyOS 客户端

> 2026-08-05 本地开发决策：Compose 只运行 PostgreSQL、Redis、SearXNG；Server 与 Web 分别使用 uv 和 Vite 在本机运行。API/Web 容器化保留为后续发布阶段工作，不进入当前调试链路。

## 1. 决策摘要

后续开发冻结鸿蒙端，优先完成 Server 与 Web 的可交付闭环。目标不是继续增加页面或平台数量，而是把当前“可演示的同步 MVP”升级为：

- 可从新环境重复部署；
- 长任务可持久化、恢复、取消和重试；
- Agent 在固定业务工作流和权限边界内运行；
- B站、小红书等来源可通过公开搜索、公开详情和用户授权导入形成可追溯证据；
- Web 能完整呈现任务进度、结构化事实、来源与不确定性。

目标架构采用“固定工作流控制执行，Agent Harness 处理不确定性”的混合模式。数据库、状态、权限、审核和发布由固定工作流控制；意图理解、候选比较、信息提取和自然语言生成由 Agent 负责。

## 2. 当前基线

### 2.1 已验证运行状态

- PostgreSQL 15 容器健康并接受 `aiyou` 数据库连接。
- Redis 7 容器可返回 `PONG`。
- SearXNG 首页返回 HTTP 200。
- 当前仓库 `docker-compose.yml` 按本地开发决策只编排 PostgreSQL、Redis、SearXNG。
- API 与 Web 分别在宿主机 8000、5173 端口运行，本地调试不经过 Nginx。
- Compose 废弃的 `version` 字段已删除。

因此当前状态应描述为“基础依赖环境已就绪”，而不是“Server/Web 全链路容器化完成”。

### 2.2 现有能力

- FastAPI 已提供认证、用户、行程、路书、对话、POI、路线、内容、采集和证据 API。
- Web 已有聊天、行程、路线、POI、内容来源和搜索发现页面。
- Agent 已有 Planner、QA、Roadbook 和工具注册机制。
- 搜索发现已能执行 SearXNG 搜索、LLM 提取和内容入库。
- 路线和 POI 已有最小证据展示链路。

### 2.3 主要缺口

- 后端没有可执行测试基线。
- 数据库不能仅依赖 Alembic 从空库完整重建。
- 搜索发现仍占用一个同步 HTTP 请求。
- 任务没有 URL 级状态、事件、取消、重试和恢复。
- LLM 提取结果主要保存在 `extra_metadata`，缺少正式事实模型。
- Agent Loop 缺少步骤、超时、预算、权限和审批约束。
- Web 缺少统一任务详情、SSE、失败项重试和结果联动。
- 本地启动、迁移、健康检查和联调流程需要保持可重复；生产反向代理与容器发布延后验收。

## 3. 目标架构

```text
Browser
  -> Vite dev server (local development)
      -> FastAPI REST / WebSocket / SSE (local process)
          -> Application Services
              -> Fixed Workflow Runtime
                  -> Collection Scheduler / Pipeline
                  -> Trip Commit Workflow
                  -> Review / Publish Workflow
              -> Agent Harness
                  -> Planner / QA / Roadbook
                  -> Tool Gateway
              -> Evidence Service
          -> PostgreSQL (system of record)
          -> Redis (cache / rate limit / optional transient fan-out)
          -> SearXNG and approved content connectors
```

### 3.1 事实源边界

- PostgreSQL：任务、租约、事件、内容版本、结构化事实、审核结果和业务数据的唯一事实源。
- Redis：缓存、限流、短期锁和可选事件通知，不作为 M19 任务状态事实源。
- SearXNG：候选发现能力，不是内容事实源。
- Agent：生成候选和解释，不直接决定持久化状态或发布状态。

## 4. Server 优化设计

### 4.1 应用与交付基线

新增或整理：

- `server/app/lifespan.py`：初始化数据库探针、调度器和关闭流程。
- `server/services/health_service.py`：依赖健康报告。
- `/health/live`：进程存活。
- `/health/ready`：数据库、调度器和必要配置是否就绪。
- `/health/dependencies`：PostgreSQL、Redis、SearXNG 分项状态，不暴露密钥和连接串。
- `.env.example`：开发环境必需变量和安全默认值。
- `docs/DEVELOPMENT.md`：本地与 Docker 启动、迁移、测试、排障。

本地 Docker 依赖：

```text
postgres + redis + searxng
```

API 启动前由开发者执行 Alembic upgrade，随后使用 uvicorn `--reload`；Web 使用 Vite。生产 Compose 与 Nginx 在发布阶段恢复，不影响当前业务接口设计。

### 4.2 数据库迁移

- 建立包含现有全部核心表的 Alembic baseline。
- 新迁移必须支持 `upgrade -> downgrade -> upgrade` 测试。
- `deploy/init.sql` 只用于兼容或数据初始化，不再作为核心 Schema 的唯一来源。
- 数据迁移和枚举扩展不得依赖人工进入数据库修改。

### 4.3 异步任务中心

扩展 `collection_tasks`：

- `owner_id`、`stage`、`progress`；
- `idempotency_key`、`request_hash`；
- `lease_owner`、`lease_expires_at`、`heartbeat_at`；
- `cancel_requested_at`；
- `parent_task_id`、`retry_mode`；
- 成功、失败、跳过和降级统计。

新增：

- `collection_task_items`：每个 URL 的阶段和状态；
- `collection_task_events`：持久化事件游标；
- `content_versions`：原始、清洗和结构化版本。

API 契约：

```text
POST   /api/v1/collection/tasks                    -> 202
GET    /api/v1/collection/tasks
GET    /api/v1/collection/tasks/{id}
GET    /api/v1/collection/tasks/{id}/items
GET    /api/v1/collection/tasks/{id}/events        -> JSON / SSE
POST   /api/v1/collection/tasks/{id}/cancel        -> 202
POST   /api/v1/collection/tasks/{id}/retry         -> 202
```

删除客户端直接 PATCH 任务状态的能力。搜索发现接口作为兼容入口，内部统一转换为异步任务。

### 4.4 数据采集流水线

固定阶段：

```text
planning
 -> discovering
 -> pre_scoring
 -> fetching
 -> cleaning
 -> extracting
 -> resolving
 -> validating
 -> persisting
 -> completed / partial_success / failed / cancelled
```

支持五种模式：

- `search_discovery`：公开搜索和来源索引；
- `deep_fetch`：Top-N 公开详情采集；
- `user_url`：用户指定 URL；
- `browser_import`：用户授权浏览器导入；
- `batch_import` / `refresh`：批量导入和过期刷新。

平台能力通过统一协议暴露，不在业务服务中直接解析第三方私有响应：

```python
class ContentCollector(Protocol):
    async def discover(self, request: DiscoverRequest) -> list[Candidate]: ...
    async def fetch(self, candidate: Candidate) -> ContentSnapshot: ...
    async def cancel(self, handle: str) -> None: ...
    def capabilities(self) -> CollectorCapabilities: ...
```

首版策略：

- B站：公开搜索、视频元数据、公开字幕；用户有权提供的文件可本地 ASR。
- 小红书：搜索索引优先；公开详情可访问时补充；高价值笔记通过用户主动授权的浏览器导入和图片 OCR 获取。
- 任何平台均不绕过验证码、访问控制和登录风控。
- 深度采集失败必须保留 `search_only` 结果并记录降级原因。

### 4.5 结构化事实与证据

新增 `content_facts`：

- 主体：POI、路线、城市、路段；
- 谓词：开放时间、门票、停车、路况、海拔、季节、充电、住宿、风险；
- 值、单位和限定条件；
- `observed_at`、`valid_until`；
- 提取器和 Prompt 版本；
- `confidence`、`review_status`。

新增 `fact_evidence_links`，保存事实与来源、内容版本、原文片段或视频时间戳的关联。

评分分离为：

- `relevance_score`：与查询的相关度；
- `content_quality_score`：内容质量；
- `fact_confidence`：具体事实可信度。

高置信动态事实至少需要一个官方来源，或两个相互独立的非官方来源。过期事实不作为确定性结论提供给 Agent。

### 4.6 Agent Harness

在现有 `BaseAgent` 外建立统一 Runner：

- 最大步骤、总超时、Token 和费用预算；
- Tool 超时、错误分类、重试和取消；
- Tool 分类：`READ_ONLY`、`WRITE`、`EXTERNAL_SIDE_EFFECT`、`APPROVAL_REQUIRED`；
- AgentRun、AgentStep、ToolCall、Artifact 事件；
- 结构化输出校验；
- Prompt、模型和 Tool 版本记录；
- 可回放评测。

行程生成改为：

```text
Agent 生成 TripDraft
 -> 固定校验器检查日期、里程、证据和约束
 -> 用户确认
 -> TripCommitWorkflow 持久化
```

Agent 不直接提交数据库事务。

### 4.7 安全与可观测性

- 生产模式禁止默认 JWT 密钥和 DEBUG。
- 日志统一包含 `request_id`、`task_id`、`agent_run_id`、`user_id`。
- URL 日志移除 query 中的 Token、Cookie 和签名参数。
- 外部请求统一超时、重试、速率限制和 SSRF 检查。
- 指标覆盖任务耗时、阶段耗时、成功率、降级率、重试率、LLM 用量和来源质量。

## 5. Web 优化设计

### 5.1 信息架构

保留主要导航，但明确四条产品路径：

1. AI 规划：对话、草稿校验、确认落库；
2. 我的行程：列表、详情、路书；
3. 内容中心：来源、结构化事实、审核；
4. 采集中心：创建任务、实时进度、历史和重试。

鸿蒙端路由和适配不进入当前迭代。

### 5.2 API 与状态层

- 从页面内零散请求收口为类型化 API 模块。
- 统一 `ApiError`，解析错误码、可重试性和用户可行动提示。
- Pinia 增加 `auth`、`chat`、`trip`、`collection`、`content` Store。
- 所有长任务以 task id 为状态键，刷新页面后可恢复。
- REST、WebSocket、SSE 事件采用统一 TypeScript discriminated union。

### 5.3 AI 规划页面

- 保留流式对话。
- Tool 调用展示为简洁时间线，不暴露原始异常和敏感参数。
- `TripDraft` 使用结构化卡片呈现校验结果、数据来源和不确定性。
- 用户确认后才创建正式行程。
- 证据不足时展示“需要补充信息/仅供参考”，不伪装为确定结论。

### 5.4 采集任务中心

创建任务后立即进入 `/discover/crawl/:taskId`：

- 显示总进度、当前阶段、耗时和统计；
- 显示 URL 级阶段、来源、失败原因和降级状态；
- 支持取消、失败项重试和复用条件创建任务；
- SSE 为主，断线后按事件游标恢复，轮询只作为降级；
- 完成后跳转内容中心并按 `task_id` 自动筛选。

### 5.5 内容与证据中心

内容来源页升级为三层查看：

- 来源索引；
- 内容版本与采集状态；
- 结构化事实与证据片段。

增加审核动作：接受、修正、拒绝、标记过期。路线和 POI 页面展示来源、更新时间、评分依据和冲突事实。

### 5.6 体验与性能

- 路由级懒加载和大包拆分。
- 地图组件只在需要时加载。
- 对长列表使用分页或虚拟滚动。
- 统一加载、空状态、部分成功和错误反馈。
- 保留当前品牌设计令牌，不在功能改造期间进行第三轮大规模视觉重做。

## 6. 实施路线

| 阶段 | 范围 | 预计 | 完成门禁 |
|---|---|---:|---|
| S0 | 测试、迁移、健康检查、本地 Server/Web 启动 | 3–5 天 | 三项 Docker 依赖健康，Server/Web 本地启动和测试通过 |
| S1 | PostgreSQL 异步任务中心 | 5–8 天 | 202、恢复、取消、重试、幂等、SSE 通过 |
| S2 | Web 采集任务中心 | 3–5 天 | 长任务可离开页面并恢复，失败项可重试 |
| S3 | Top-N 深度采集与授权导入 | 6–10 天 | B站与小红书各有一条可复核采集路径 |
| S4 | 结构化事实、评分、审核 | 5–8 天 | 事实可追溯、过期受控、审核可执行 |
| S5 | Agent Harness 与 TripDraft 门禁 | 5–8 天 | Agent 受预算和权限约束，确认后才落库 |
| S6 | 端到端验收与发布 | 3–5 天 | 固定场景、回归、本地联调 smoke 全通过，再设计生产部署 |

S0、S1 是所有后续工作的前置依赖。S3 和 S5 可以在接口稳定后局部并行，但不得绕过 S1 的任务与事件模型。

## 7. 首个端到端验收场景

固定使用“川西五日自驾”作为黄金场景：

1. 创建公开搜索任务并立即返回 task id；
2. 搜索 B站、小红书和官方来源候选；
3. 对 Top 3–5 执行公开详情或授权导入；
4. 提取路线、停车、路况、海拔、季节和避坑事实；
5. 至少一个动态事实完成官方或双来源验证；
6. Planner 只消费达到阈值的有效事实；
7. Web 展示来源和不确定性；
8. 用户确认 TripDraft 后创建正式行程；
9. 全链路可通过 task id 和 agent run id 回放。

## 8. 量化验收指标

- 异步任务创建响应时间小于 1 秒。
- 调度器重启后任务可恢复且不重复提交结果。
- SSE 事件可通过 `Last-Event-ID` 回放。
- 每个已发布事实 100% 可追溯到来源和证据位置。
- Top-N 候选人工相关率不低于 80%。
- 黄金测试集结构化字段准确率不低于 90%。
- URL/内容重复率低于 5%。
- 高置信动态事实满足官方来源或双来源规则。
- Agent 对动态事实的来源引用覆盖率为 100%。
- Compose 中 PostgreSQL、Redis、SearXNG 健康；本地 API readiness、Web 和全链路 smoke 全部通过。

## 9. 暂不实施

- 鸿蒙端功能开发和适配；
- 大规模登录态爬取；
- 评论全量采集；
- 多 Worker 集群和复杂消息队列；
- 向量数据库和通用知识图谱平台；
- 新一轮品牌视觉重构；
- 社交、预订、支付和商业化功能。

上述能力只有在首个 Server + Web 场景闭环通过后重新评估。
