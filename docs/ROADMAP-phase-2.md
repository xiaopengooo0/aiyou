# 爱游 Phase 2—3 产品与技术实施规划

> 状态：设计基线  
> 制定日期：2026-07-14  
> 适用范围：Server、Web、数据采集、内容证据与部署体系

## 1. 阶段目标

当前项目已经形成 AI 对话、行程规划、路书、内容搜索与证据展示的 MVP。后续阶段不以继续堆叠页面和平台数量为首要目标，而是把现有同步、长耗时的搜索采集链路升级为可监控、可恢复、可扩展的异步内容流水线，并让高质量内容真正参与行程规划和旅行问答。

总体目标：

1. 建立可重复验证的交付基线。
2. 将搜索发现改造为异步任务中心。
3. 按价值筛选后接入 MCP/MediaCrawler 深度采集。
4. 建立内容质量评分与多来源证据闭环。
5. 统一 Web 产品体验与视觉系统。

## 2. 当前运行基线

2026-07-14 本地验证结果：

- PostgreSQL 15 与 Redis 7 容器健康。
- SearXNG 已启动，中文搜索探针返回有效结果。
- 数据库 `collectiontasktype` 已包含 `manual`、`url_fetch`、`batch_import`、`searxng_search`、`mcp_crawl`。
- 当前 Compose 只运行 PostgreSQL、Redis、SearXNG，API 与 Web 尚未纳入运行编排。
- SearXNG 存在非核心引擎初始化警告，需要收敛启用引擎和反向代理头配置。
- Web 可完成生产构建，但主包仍有体积告警。
- 后端测试源码缺失，pytest 当前无法收集有效测试。

## 3. 目标架构

```text
用户创建采集任务
  -> API 写入 CollectionTask
  -> Redis 队列
  -> Search Worker 搜索发现
  -> 去重与候选预评分
  -> 高价值候选进入 Deep Crawl Worker
  -> 正文清洗与 LLM 结构化提取
  -> 内容质量评分与交叉验证
  -> 内容、POI、路线证据入库
  -> Planner / QA / Web 消费

任务全过程 -> SSE 进度事件 -> Web 任务中心
```

核心原则：

- 搜索发现与深度采集解耦，深度采集故障时可降级为摘要入库。
- 所有耗时操作进入后台 worker，HTTP 请求不等待完整采集结束。
- 任务级和 URL 级状态都必须持久化。
- 只有经过预评分的 Top-N 候选进入深度采集。
- 内容必须保留来源、采集时间和可追溯证据。

## 4. M18：交付基线

预计周期：2—3 个工作日。

### 工作项

- 恢复并整理后端测试源码。
- 将数据库迁移脚本纳入版本管理。
- 为 API、PostgreSQL、Redis、SearXNG 增加健康检查。
- 将 API 服务加入 Docker Compose，Web 容器化后置。
- 删除 Compose 中废弃的 `version` 字段。
- 禁用 SearXNG 非业务引擎，修复 limiter/代理头告警。
- 固化 `.env.example` 与启动说明。
- 建立 `API -> PostgreSQL -> Redis -> SearXNG` 冒烟测试。

### 验收标准

- `docker compose up -d` 后核心服务全部健康。
- pytest 能收集并通过真实测试。
- 新环境能仅通过迁移脚本重建数据库。
- 搜索探针能创建任务并写入至少一条内容来源。

## 5. M19：异步任务中心

预计周期：3—5 个工作日。

### 技术选型

首选 ARQ 作为后台任务队列：它与现有 async Python 技术栈匹配，可直接复用 Redis，复杂度低于 Celery。Worker 必须与 API 进程隔离运行。

### API 契约

```text
POST   /api/v1/collection/tasks
GET    /api/v1/collection/tasks/{task_id}
GET    /api/v1/collection/tasks/{task_id}/items
GET    /api/v1/collection/tasks/{task_id}/events
POST   /api/v1/collection/tasks/{task_id}/cancel
POST   /api/v1/collection/tasks/{task_id}/retry
```

创建任务返回 `202 Accepted`，前端通过 SSE 接收单向进度事件；SSE 断开时降级为 3—5 秒轮询。

### 状态机

```text
pending
  -> searching
  -> filtering
  -> crawling
  -> extracting
  -> scoring
  -> persisting
  -> completed

任意执行阶段 -> failed | cancelled
```

### 数据模型

扩展 `collection_tasks`：

- `stage`
- `progress`
- `total_items`
- `processed_items`
- `success_items`
- `failed_items`
- `heartbeat_at`
- `cancel_requested`
- `idempotency_key`
- `statistics` JSONB

新增 `collection_task_items`：

- 任务与 URL
- 平台和处理阶段
- 状态、重试次数与错误摘要
- 搜索排名和候选评分
- 关联的 `content_source_id`
- 开始、完成与最近心跳时间

### 可靠性要求

- 同一幂等键不得重复创建活跃任务。
- 单项失败不导致整个批次立即失败。
- worker 崩溃后可识别并恢复超时任务。
- 外部请求指数退避，默认最多重试两次。
- 任务取消为协作式取消，worker 在阶段边界检查取消标记。

## 6. M20：深度采集 MVP

预计周期：4—6 个工作日。

### 首批范围

- 小红书
- 知乎
- Bilibili

不在首批范围内的平台继续使用公开搜索摘要模式。

### 统一适配器

```python
class DeepCrawler(Protocol):
    async def submit(self, request: CrawlRequest) -> CrawlHandle: ...
    async def status(self, handle: CrawlHandle) -> CrawlStatus: ...
    async def result(self, handle: CrawlHandle) -> list[CrawledContent]: ...
    async def cancel(self, handle: CrawlHandle) -> None: ...
```

MediaCrawler/MCP 只是该协议的一个实现，业务服务不得直接依赖具体爬虫的响应格式。

### 候选预评分

| 维度 | 权重 |
|---|---:|
| 与搜索主题相关性 | 30% |
| 平台与来源可信度 | 20% |
| 内容时效性 | 15% |
| 摘要完整度 | 15% |
| 与已有内容重复度 | 10% |
| 用户指定平台偏好 | 10% |

每个任务默认仅对 Top 3—5 候选进行深度采集，数量可配置但必须设置上限。

### 降级策略

- 深度采集服务不可用：保存 SearXNG 摘要并标记 `search_only`。
- 单平台触发限流：暂停该平台，继续处理其他平台。
- 登录失效：任务标记为 `needs_auth`，不无限重试。
- 单 URL 超时：记录失败项，任务继续运行。

## 7. M21：Web 采集任务中心

预计周期：2—3 个工作日。

### 页面能力

- 创建任务后立即进入任务详情，而非等待完整响应。
- 展示阶段、进度、耗时、成功数和失败数。
- 展示每个 URL 的处理阶段和降级状态。
- 支持任务取消、失败项重试和条件复用。
- 增加搜索历史。
- 完成后携带 `task_id` 跳转内容列表并自动筛选。
- 展示 LLM 提取结果，不再只保存在 `extra_metadata`。
- 区分 `search_only`、`deep_crawl` 和降级结果。

### 体验要求

- 不使用高频轮询作为主通道。
- 加载、空状态、错误、部分成功均有独立反馈。
- 长任务可以离开页面，返回后继续查看进度。
- 任务失败时展示可行动的错误信息，而非原始异常堆栈。

## 8. M22：质量与证据闭环

预计周期：4—6 个工作日。

### 评分结构

- `relevance_score`：主题相关度
- `source_score`：来源可信度
- `freshness_score`：时效性
- `completeness_score`：内容与字段完整性
- `corroboration_score`：独立来源交叉验证程度
- `quality_score`：综合质量

### 业务规则

- 单篇热门内容不能直接成为高置信证据。
- 多个独立来源支持相同事实时提高置信度。
- 广告、软文和内容农场降低来源分。
- 路况、施工、营业时间等动态信息必须设置过期时间。
- Planner 与 QA 默认只消费达到阈值的证据。
- 证据不足时向用户说明不确定性，不生成伪确定结论。

### 消费场景

- Planner：辅助选择 POI、路线与每日节奏。
- QA：回答目的地、路况和避坑问题并附来源。
- Roadbook：生成注意事项和时效性提醒。
- Web：展示评分依据、来源和更新时间。

## 9. Web 视觉体验升级

视觉目标是“温暖、克制、可信赖的旅行工具”：减少科技后台感和过量装饰，使用自然纸张色、深海蓝与低饱和暖色建立品牌识别，通过更大的留白、清晰排版和轻量动效营造现代感与松弛感。

实施顺序：

1. 全局设计令牌、字体、背景、表单与按钮。
2. 应用导航和页面容器。
3. Chat、Trips、Trip Detail 三个核心流程。
4. Discover、POI、Content、Crawl 等探索页面。
5. Login、Profile、Roadbook 及响应式细节。
6. 动效、无障碍和构建体积优化。

视觉改造不得改变现有业务 API 契约；每批改造后必须通过 `vue-tsc` 与 Vite 生产构建。

## 10. 推荐实施顺序

| 顺序 | 里程碑 | 周期 | 交付结果 |
|---:|---|---:|---|
| 1 | M18 交付基线 | 2—3 天 | 测试、迁移、健康检查、API Compose |
| 2 | Web 视觉系统 v0/v1 | 2—4 天 | 全局语言与核心页面体验统一 |
| 3 | M19 异步任务中心 | 3—5 天 | Redis worker、任务状态、SSE、重试取消 |
| 4 | M20 深度采集 MVP | 4—6 天 | 三个平台的 Top-N 深度采集 |
| 5 | M21 采集管理 Web | 2—3 天 | 实时进度、历史、失败重试、结果联动 |
| 6 | M22 质量证据闭环 | 4—6 天 | 内容评分、交叉验证、Agent 消费 |

## 11. 完成定义

一个里程碑只有同时满足以下条件才视为完成：

- 功能验收场景通过。
- 自动化测试通过。
- 数据库变更具有可回滚迁移。
- 日志包含任务 ID 和关键阶段。
- 错误信息可定位且不泄露密钥。
- 文档、配置模板和启动方式同步更新。
- Web 变更通过类型检查、生产构建和响应式检查。

