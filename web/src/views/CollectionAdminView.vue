<template>
  <div class="admin-page">
    <header class="admin-header">
      <div class="header-main">
        <button class="back-button" type="button" @click="$router.push('/')">← 返回工作台</button>
        <div>
          <p class="eyebrow">COLLECTION OPERATIONS</p>
          <h1>数据采集管理</h1>
          <p class="subtitle">统一管理采集任务、运行诊断、内容来源与结构化事实</p>
        </div>
        <div class="runtime-state" :class="{ warning: pageError }">
          <span></span>{{ pageError ? '部分服务异常' : '采集服务运行中' }}
        </div>
      </div>
    </header>

    <main class="admin-main">
      <section class="metric-grid">
        <article class="metric-card">
          <span class="metric-label">任务总量</span>
          <strong>{{ tasks.length }}</strong>
          <small>当前账号可见任务</small>
        </article>
        <article class="metric-card active">
          <span class="metric-label">执行中</span>
          <strong>{{ activeTaskCount }}</strong>
          <small>等待与运行任务</small>
        </article>
        <article class="metric-card success">
          <span class="metric-label">采集来源</span>
          <strong>{{ sources.length }}</strong>
          <small>{{ activeSourceCount }} 个正常来源</small>
        </article>
        <article class="metric-card review">
          <span class="metric-label">待审核事实</span>
          <strong>{{ pendingFactCount }}</strong>
          <small>共 {{ facts.length }} 条事实</small>
        </article>
      </section>

      <div class="workspace-tabs" role="tablist">
        <button :class="{ active: activeTab === 'tasks' }" @click="activeTab = 'tasks'">
          任务中心 <span>{{ tasks.length }}</span>
        </button>
        <button :class="{ active: activeTab === 'data' }" @click="activeTab = 'data'">
          采集数据 <span>{{ sources.length }}</span>
        </button>
        <div class="tab-actions">
          <button class="ghost-button" type="button" :disabled="refreshing" @click="refreshAll">
            {{ refreshing ? '刷新中…' : '刷新数据' }}
          </button>
          <button v-if="activeTab === 'tasks'" class="primary-button" type="button" @click="showCreate = !showCreate">
            {{ showCreate ? '收起创建' : '新建采集任务' }}
          </button>
        </div>
      </div>

      <p v-if="pageError" class="page-error">{{ pageError }}</p>

      <section v-if="activeTab === 'tasks'" class="task-workspace">
        <Transition name="panel">
          <form v-if="showCreate" class="create-panel" @submit.prevent="startDiscover">
            <div class="panel-heading">
              <div>
                <p class="section-kicker">NEW JOB</p>
                <h2>创建搜索采集任务</h2>
              </div>
              <span>任务将异步执行，可离开页面后继续运行</span>
            </div>
            <div class="create-grid">
              <label class="field query-field">
                <span>搜索主题</span>
                <input v-model="form.query" type="text" placeholder="例如：平潭三日自驾攻略" />
              </label>
              <label class="field">
                <span>时间范围</span>
                <select v-model="form.time_range">
                  <option value="">不限</option>
                  <option value="day">最近一天</option>
                  <option value="week">最近一周</option>
                  <option value="month">最近一月</option>
                  <option value="year">最近一年</option>
                </select>
              </label>
              <label class="field compact-field">
                <span>单平台上限</span>
                <input v-model.number="form.max_results" type="number" min="1" max="100" />
              </label>
            </div>
            <div class="platform-row">
              <span class="field-title">采集平台</span>
              <button
                v-for="platform in platformOptions"
                :key="platform.value"
                type="button"
                class="platform-chip"
                :class="{ selected: form.platforms.includes(platform.value) }"
                @click="togglePlatform(platform.value)"
              >{{ platform.label }}</button>
            </div>
            <div class="create-footer">
              <label class="check-field">
                <input v-model="form.extract_facts" type="checkbox" />
                <span>完成搜索后调用模型提取结构化事实</span>
              </label>
              <span v-if="createError" class="inline-error">{{ createError }}</span>
              <button class="primary-button" type="submit" :disabled="!canCreate">
                {{ creating ? '正在创建…' : '提交采集任务' }}
              </button>
            </div>
          </form>
        </Transition>

        <div class="task-layout">
          <section class="list-panel">
            <div class="list-toolbar">
              <div>
                <p class="section-kicker">JOBS</p>
                <h2>任务列表</h2>
              </div>
              <div class="filters">
                <input v-model="taskSearch" type="search" placeholder="搜索任务或平台" />
                <select v-model="taskStatus">
                  <option value="all">全部状态</option>
                  <option value="pending">等待中</option>
                  <option value="running">运行中</option>
                  <option value="completed">已完成</option>
                  <option value="partial_success">部分完成</option>
                  <option value="failed">失败</option>
                  <option value="cancelled">已取消</option>
                </select>
              </div>
            </div>

            <div v-if="tasksLoading" class="empty-block">正在加载采集任务…</div>
            <div v-else-if="filteredTasks.length === 0" class="empty-block">没有符合条件的任务</div>
            <div v-else class="task-table">
              <button
                v-for="task in filteredTasks"
                :key="task.id"
                type="button"
                class="task-row"
                :class="{ selected: selectedTask?.id === task.id }"
                @click="openTask(task)"
              >
                <span class="status-rail" :class="task.status"></span>
                <span class="task-main">
                  <span class="task-title">{{ task.name }}</span>
                  <span class="task-meta">
                    {{ task.target_platform || '全部平台' }} · {{ formatDateTime(task.created_at) }}
                  </span>
                  <span class="progress-track"><i :style="{ width: `${task.progress}%` }"></i></span>
                </span>
                <span class="task-counts">
                  <strong>{{ task.success_count }}</strong>
                  <small>成功</small>
                </span>
                <span class="status-badge" :class="task.status">{{ statusLabel(task.status) }}</span>
                <span class="row-arrow">›</span>
              </button>
            </div>
          </section>

          <aside class="detail-panel">
            <div v-if="!selectedTask" class="detail-empty">
              <div class="detail-empty-icon">◎</div>
              <h3>选择一条任务</h3>
              <p>查看配置、执行进度、URL 子项与事件时间线</p>
            </div>
            <template v-else>
              <div class="detail-header">
                <div>
                  <p class="section-kicker">JOB DETAIL</p>
                  <h2>{{ selectedTask.name }}</h2>
                </div>
                <span class="status-badge" :class="selectedTask.status">{{ statusLabel(selectedTask.status) }}</span>
              </div>
              <div class="detail-progress">
                <div><span>{{ stageLabel(selectedTask.stage) }}</span><strong>{{ selectedTask.progress }}%</strong></div>
                <span class="progress-track large"><i :style="{ width: `${selectedTask.progress}%` }"></i></span>
              </div>
              <div class="detail-stat-grid">
                <div><strong>{{ selectedTask.total_count }}</strong><span>处理总量</span></div>
                <div><strong>{{ selectedTask.success_count }}</strong><span>成功</span></div>
                <div><strong>{{ selectedTask.failed_count }}</strong><span>失败</span></div>
                <div><strong>{{ selectedTask.degraded_count }}</strong><span>降级</span></div>
              </div>
              <div class="detail-actions">
                <button
                  v-if="isActiveTask(selectedTask)"
                  class="danger-button"
                  type="button"
                  @click="cancelTask(selectedTask.id)"
                >取消任务</button>
                <button
                  v-else-if="canRetryTask(selectedTask)"
                  class="secondary-button"
                  type="button"
                  @click="retryTask(selectedTask.id)"
                >重试任务</button>
                <button class="ghost-button" type="button" @click="loadTaskDetail(selectedTask.id)">刷新详情</button>
              </div>
              <p v-if="selectedTask.error_message" class="detail-error">{{ selectedTask.error_message }}</p>

              <div class="detail-section">
                <h3>任务配置</h3>
                <dl class="config-list">
                  <div><dt>搜索主题</dt><dd>{{ configValue('query') || '—' }}</dd></div>
                  <div><dt>目标平台</dt><dd>{{ selectedTask.target_platform || '全部平台' }}</dd></div>
                  <div><dt>事实提取</dt><dd>{{ configValue('extract_facts') === false ? '关闭' : '开启' }}</dd></div>
                  <div><dt>任务 ID</dt><dd class="mono">{{ selectedTask.id }}</dd></div>
                </dl>
              </div>

              <div class="detail-section">
                <div class="section-title-row"><h3>渠道诊断</h3><span>{{ platformDiagnostics.length }} 个渠道</span></div>
                <div v-if="platformDiagnostics.length === 0" class="mini-empty">任务完成后将显示各渠道命中与降级情况</div>
                <div v-else class="channel-grid">
                  <article
                    v-for="channel in platformDiagnostics"
                    :key="channel.platform"
                    class="channel-card"
                    :class="{ degraded: channel.degraded, failed: channel.failed }"
                  >
                    <div><strong>{{ platformLabel(channel.platform) }}</strong><em>{{ channel.failed ? '失败' : channel.degraded ? '已降级' : '正常' }}</em></div>
                    <p>{{ channel.backend }}</p>
                    <small>命中 {{ channel.matched }} · 接纳 {{ channel.accepted }} · 过滤 {{ channel.filtered }}</small>
                    <span v-if="channel.error">{{ channel.error }}</span>
                  </article>
                </div>
              </div>

              <div class="detail-section">
                <div class="section-title-row"><h3>URL 子项</h3><span>{{ taskItems.length }}</span></div>
                <div v-if="detailLoading" class="mini-empty">正在加载…</div>
                <div v-else-if="taskItems.length === 0" class="mini-empty">当前流水线尚未生成 URL 子项</div>
                <div v-else class="item-list">
                  <a v-for="item in taskItems" :key="item.id" :href="item.source_url" target="_blank" rel="noopener" class="item-row">
                    <span class="item-status" :class="item.status"></span>
                    <span><strong>{{ item.platform || hostOf(item.source_url) }}</strong><small>{{ item.source_url }}</small></span>
                    <em>{{ item.status }}</em>
                  </a>
                </div>
              </div>

              <div class="detail-section">
                <div class="section-title-row"><h3>事件时间线</h3><span>{{ taskEvents.length }}</span></div>
                <div v-if="taskEvents.length === 0" class="mini-empty">暂无事件</div>
                <ol v-else class="event-list">
                  <li v-for="event in taskEvents" :key="event.id">
                    <span class="event-dot"></span>
                    <div><strong>{{ eventLabel(event.event_type) }}</strong><small>{{ eventSummary(event) }}{{ formatDateTime(event.created_at) }} · {{ stageLabel(event.stage || '') }}</small></div>
                  </li>
                </ol>
              </div>
            </template>
          </aside>
        </div>
      </section>

      <section v-else class="data-workspace">
        <div class="data-toolbar">
          <div>
            <p class="section-kicker">COLLECTED DATA</p>
            <h2>来源与事实管理</h2>
          </div>
          <div class="filters">
            <input v-model="sourceSearch" type="search" placeholder="搜索标题、URL 或事实主体" />
            <select v-model="sourceStatus">
              <option value="all">全部来源状态</option>
              <option value="active">正常</option>
              <option value="archived">已归档</option>
              <option value="broken">异常</option>
            </select>
            <select v-model="factStatus">
              <option value="all">全部事实状态</option>
              <option value="pending">待审核</option>
              <option value="accepted">已采纳</option>
              <option value="rejected">已拒绝</option>
              <option value="expired">已过期</option>
            </select>
          </div>
        </div>

        <div class="data-layout">
          <section class="data-panel">
            <div class="panel-title"><h3>内容来源</h3><span>{{ filteredSources.length }} 条</span></div>
            <div v-if="dataLoading" class="empty-block">正在加载采集数据…</div>
            <div v-else-if="filteredSources.length === 0" class="empty-block">暂无符合条件的内容来源</div>
            <div v-else class="source-table">
              <article v-for="source in filteredSources" :key="source.id" class="source-row">
                <div class="source-icon" :class="source.source_type">{{ sourceTypeShort(source.source_type) }}</div>
                <div class="source-main">
                  <a :href="source.url" target="_blank" rel="noopener">{{ source.title }}</a>
                  <span>{{ hostOf(source.url) }} · {{ sourceTypeLabel(source.source_type) }} · {{ formatDateTime(source.created_at) }}</span>
                  <p>{{ source.summary || '暂无摘要' }}</p>
                </div>
                <span class="source-state" :class="source.status">{{ sourceStatusLabel(source.status) }}</span>
                <select :value="source.status" @change="changeSourceStatus(source.id, ($event.target as HTMLSelectElement).value)">
                  <option value="active">设为正常</option>
                  <option value="archived">归档</option>
                  <option value="broken">标记异常</option>
                </select>
              </article>
            </div>
          </section>

          <aside class="fact-panel">
            <div class="panel-title"><h3>事实审核队列</h3><span>{{ filteredFacts.length }} 条</span></div>
            <div v-if="dataLoading" class="empty-block">正在加载事实…</div>
            <div v-else-if="filteredFacts.length === 0" class="empty-block">暂无符合条件的事实</div>
            <div v-else class="fact-list">
              <article v-for="fact in filteredFacts" :key="fact.id" class="fact-card">
                <div class="fact-head">
                  <span>{{ predicateLabel(fact.predicate) }}</span>
                  <em :class="fact.review_status">{{ factStatusLabel(fact.review_status) }}</em>
                </div>
                <h4>{{ fact.subject_name }}</h4>
                <p>{{ displayFactValue(fact.value) }}</p>
                <div class="confidence"><span><i :style="{ width: `${Number(fact.confidence) * 100}%` }"></i></span>{{ Math.round(Number(fact.confidence) * 100) }}%</div>
                <div class="fact-actions">
                  <button type="button" @click="reviewFact(fact.id, 'accepted')">采纳</button>
                  <button type="button" @click="reviewFact(fact.id, 'rejected')">拒绝</button>
                  <button type="button" @click="reviewFact(fact.id, 'expired')">过期</button>
                </div>
              </article>
            </div>
          </aside>
        </div>
      </section>
    </main>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue'
import { contentApi, streamCollectionTaskEvents } from '@/api'
import type { CollectionTask, CollectionTaskEvent, CollectionTaskItem, ContentFact, ContentSource } from '@/types'

type TaskStatus = CollectionTask['status']
type ReviewStatus = ContentFact['review_status']
type PlatformDiagnostic = {
  platform: string
  backend: string
  matched: number
  accepted: number
  filtered: number
  degraded: boolean
  failed: boolean
  error: string | null
}

const platformOptions = [
  { value: 'xhs', label: '小红书' }, { value: 'zhihu', label: '知乎' },
  { value: 'bili', label: 'B站' }, { value: 'dy', label: '抖音' },
  { value: 'wb', label: '微博' }, { value: 'tieba', label: '携程/贴吧' },
  { value: 'open_web', label: '开放网页' },
]

const activeTab = ref<'tasks' | 'data'>('tasks')
const showCreate = ref(false)
const creating = ref(false)
const refreshing = ref(false)
const tasksLoading = ref(true)
const dataLoading = ref(true)
const detailLoading = ref(false)
const pageError = ref('')
const createError = ref('')
const tasks = ref<CollectionTask[]>([])
const sources = ref<ContentSource[]>([])
const facts = ref<ContentFact[]>([])
const selectedTask = ref<CollectionTask | null>(null)
const taskItems = ref<CollectionTaskItem[]>([])
const taskEvents = ref<CollectionTaskEvent[]>([])
const taskSearch = ref('')
const taskStatus = ref('all')
const sourceSearch = ref('')
const sourceStatus = ref('all')
const factStatus = ref('all')

const form = reactive({
  query: '', platforms: platformOptions.map(item => item.value), time_range: '',
  max_results: 20, extract_facts: true,
})

let refreshTimer: ReturnType<typeof setInterval> | null = null
let eventAbort: AbortController | null = null
let watchedTaskId: string | null = null
const latestEventId = ref(0)

const activeTaskCount = computed(() => tasks.value.filter(isActiveTask).length)
const activeSourceCount = computed(() => sources.value.filter(source => source.status === 'active').length)
const pendingFactCount = computed(() => facts.value.filter(fact => fact.review_status === 'pending').length)
const canCreate = computed(() => form.query.trim().length > 0 && form.platforms.length > 0 && !creating.value)
const platformDiagnostics = computed<PlatformDiagnostic[]>(() => {
  const raw = selectedTask.value?.result_summary
  if (!raw) return []
  try {
    const summary = JSON.parse(raw) as { platform_stats?: Record<string, Omit<PlatformDiagnostic, 'platform' | 'failed'>> }
    return Object.entries(summary.platform_stats || {}).map(([platform, item]) => ({
      platform,
      backend: String(item.backend || 'unknown'),
      matched: Number(item.matched || 0),
      accepted: Number(item.accepted || 0),
      filtered: Number(item.filtered || 0),
      degraded: Boolean(item.degraded),
      failed: Boolean(item.error && Number(item.matched || 0) === 0 && item.backend === 'searxng'),
      error: item.error ? String(item.error) : null,
    }))
  } catch { return [] }
})
const filteredTasks = computed(() => {
  const needle = taskSearch.value.trim().toLowerCase()
  return tasks.value.filter(task => {
    const matchesStatus = taskStatus.value === 'all' || task.status === taskStatus.value
    const haystack = `${task.name} ${task.target_platform || ''}`.toLowerCase()
    return matchesStatus && (!needle || haystack.includes(needle))
  })
})
const filteredSources = computed(() => {
  const needle = sourceSearch.value.trim().toLowerCase()
  return sources.value.filter(source => {
    const matchesStatus = sourceStatus.value === 'all' || source.status === sourceStatus.value
    return matchesStatus && (!needle || `${source.title} ${source.url}`.toLowerCase().includes(needle))
  })
})
const filteredFacts = computed(() => {
  const needle = sourceSearch.value.trim().toLowerCase()
  return facts.value.filter(fact => {
    const matchesStatus = factStatus.value === 'all' || fact.review_status === factStatus.value
    return matchesStatus && (!needle || `${fact.subject_name} ${fact.predicate} ${displayFactValue(fact.value)}`.toLowerCase().includes(needle))
  })
})

function isActiveTask(task: CollectionTask) { return task.status === 'pending' || task.status === 'running' }
function canRetryTask(task: CollectionTask) { return ['failed', 'partial_success', 'cancelled'].includes(task.status) }
function togglePlatform(value: string) {
  const index = form.platforms.indexOf(value)
  index >= 0 ? form.platforms.splice(index, 1) : form.platforms.push(value)
}
function statusLabel(status: TaskStatus | string) {
  return ({ pending: '等待中', running: '运行中', completed: '已完成', partial_success: '部分完成', failed: '失败', cancelled: '已取消' } as Record<string, string>)[status] || status
}
function stageLabel(stage: string) {
  return ({ planning: '任务规划', discovering: '搜索发现', collecting: '内容采集', extracting: '事实提取', completed: '执行完成', partial_success: '部分完成', failed: '执行失败', cancelled: '已取消' } as Record<string, string>)[stage] || stage || '—'
}
function eventLabel(type: string) {
  return ({ 'task.created': '任务已创建', 'task.started': 'Worker 开始执行', 'task.recovered': '任务已恢复', 'task.completed': '任务执行结束', 'task.failed': '任务执行失败', 'task.cancel_requested': '已请求取消', 'task.cancelled': '任务已取消', 'task.items_discovered': '已生成 URL 子项', 'platform.search_started': '渠道检索开始', 'platform.search_completed': '渠道检索完成', 'platform.search_degraded': '渠道已降级', 'platform.search_failed': '渠道检索失败' } as Record<string, string>)[type] || type
}
function platformLabel(platform: string) { return ({ xiaohongshu: '小红书', zhihu: '知乎', bilibili: 'B站', douyin: '抖音', weibo: '微博', ctrip: '携程', mafengwo: '马蜂窝', dianping: '大众点评', open_web: '开放网页' } as Record<string, string>)[platform] || platform }
function eventSummary(event: CollectionTaskEvent) {
  const platform = event.payload?.platform
  if (typeof platform !== 'string') return ''
  const backend = typeof event.payload?.backend === 'string' ? ` · ${event.payload.backend}` : ''
  const matched = typeof event.payload?.matched === 'number' ? ` · 命中 ${event.payload.matched}` : ''
  return `${platformLabel(platform)}${backend}${matched} · `
}
function formatDateTime(value: string | null) {
  if (!value) return '—'
  return new Intl.DateTimeFormat('zh-CN', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }).format(new Date(value))
}
function hostOf(url: string) { try { return new URL(url).hostname.replace(/^www\./, '') } catch { return url } }
function configValue(key: string) { return selectedTask.value?.config?.[key] }
function sourceTypeLabel(type: string) { return ({ official: '官方', article: '文章', video: '视频', blog: '博客', social: '社交', mixed: '综合' } as Record<string, string>)[type] || type }
function sourceTypeShort(type: string) { return ({ official: '官', article: '文', video: '视', blog: '博', social: '社', mixed: '综' } as Record<string, string>)[type] || '源' }
function sourceStatusLabel(status: string) { return ({ active: '正常', archived: '已归档', broken: '异常' } as Record<string, string>)[status] || status }
function factStatusLabel(status: string) { return ({ pending: '待审核', accepted: '已采纳', rejected: '已拒绝', corrected: '已修正', expired: '已过期' } as Record<string, string>)[status] || status }
function predicateLabel(predicate: string) { return ({ destination: '目的地', origin: '出发地', season: '季节', budget: '预算', total_days: '天数', total_distance_km: '里程', route_point: '路线点', highlight: '亮点', tip: '建议', parking_tip: '停车' } as Record<string, string>)[predicate] || predicate }
function displayFactValue(value: Record<string, unknown>) {
  const actual = 'value' in value ? value.value : value
  if (typeof actual === 'string' || typeof actual === 'number' || typeof actual === 'boolean') return String(actual)
  try { return JSON.stringify(actual, null, 0) } catch { return '—' }
}

async function fetchTasks() {
  try {
    const { data } = await contentApi.listCollectionTasks()
    tasks.value = data ?? []
    if (selectedTask.value) {
      selectedTask.value = tasks.value.find(task => task.id === selectedTask.value?.id) || selectedTask.value
    }
  } finally { tasksLoading.value = false }
}
async function fetchData() {
  try {
    const [sourceResponse, factResponse] = await Promise.all([
      contentApi.getSources({ include_inactive: true, limit: 500 }), contentApi.getFacts({ limit: 500 }),
    ])
    sources.value = sourceResponse.data ?? []
    facts.value = factResponse.data ?? []
  } finally { dataLoading.value = false }
}
async function refreshAll() {
  refreshing.value = true
  pageError.value = ''
  try { await Promise.all([fetchTasks(), fetchData()]) }
  catch { pageError.value = '部分管理数据加载失败，请检查服务状态后重试。' }
  finally { refreshing.value = false }
}
async function startDiscover() {
  if (!canCreate.value) return
  creating.value = true
  createError.value = ''
  try {
    const params: Parameters<typeof contentApi.discover>[0] = {
      query: form.query.trim(), max_results: form.max_results, extract_facts: form.extract_facts,
    }
    if (form.platforms.length < platformOptions.length) params.platforms = [...form.platforms]
    if (form.time_range) params.time_range = form.time_range
    const { data } = await contentApi.discover(params)
    await fetchTasks()
    selectedTask.value = data
    showCreate.value = false
    await loadTaskDetail(data.id)
    watchTask(data.id)
  } catch { createError.value = '任务创建失败，请检查登录状态与服务连接。' }
  finally { creating.value = false }
}
async function openTask(task: CollectionTask) {
  selectedTask.value = task
  await loadTaskDetail(task.id)
  if (isActiveTask(task)) watchTask(task.id)
}
async function loadTaskDetail(taskId: string) {
  detailLoading.value = true
  try {
    const [itemResponse, eventResponse] = await Promise.all([
      contentApi.getCollectionTaskItems(taskId), contentApi.getCollectionTaskEvents(taskId),
    ])
    taskItems.value = itemResponse.data ?? []
    taskEvents.value = eventResponse.data ?? []
  } finally { detailLoading.value = false }
}
function watchTask(taskId: string) {
  if (watchedTaskId !== taskId) latestEventId.value = 0
  watchedTaskId = taskId
  eventAbort?.abort()
  eventAbort = new AbortController()
  void streamCollectionTaskEvents(taskId, event => {
    latestEventId.value = event.id
    void fetchTasks().then(() => {
      if (selectedTask.value?.id === taskId) void loadTaskDetail(taskId)
    })
  }, { afterId: latestEventId.value, signal: eventAbort.signal }).catch(() => undefined)
}
async function cancelTask(taskId: string) { await contentApi.cancelCollectionTask(taskId); await fetchTasks(); await loadTaskDetail(taskId) }
async function retryTask(taskId: string) {
  const { data } = await contentApi.retryCollectionTask(taskId)
  selectedTask.value = data
  await fetchTasks(); await loadTaskDetail(data.id); watchTask(data.id)
}
async function changeSourceStatus(sourceId: string, status: string) {
  const { data } = await contentApi.updateSource(sourceId, { status: status as 'active' | 'archived' | 'broken' })
  const index = sources.value.findIndex(source => source.id === sourceId)
  if (index >= 0) sources.value[index] = data
}
async function reviewFact(factId: string, status: ReviewStatus) {
  if (status === 'pending' || status === 'corrected') return
  const { data } = await contentApi.reviewFact(factId, status)
  const index = facts.value.findIndex(fact => fact.id === factId)
  if (index >= 0) facts.value[index] = data
}

onMounted(async () => {
  await refreshAll()
  const active = tasks.value.find(isActiveTask)
  if (active) watchTask(active.id)
  refreshTimer = setInterval(() => { if (activeTaskCount.value > 0) void fetchTasks() }, 5000)
})
onUnmounted(() => { if (refreshTimer) clearInterval(refreshTimer); eventAbort?.abort() })
</script>

<style scoped>
.admin-page { min-height: 100vh; color: var(--color-text); background: radial-gradient(circle at 88% 0, rgba(102,139,104,.13), transparent 26%), var(--color-bg); }
.admin-header { padding: 30px 28px 26px; border-bottom: 1px solid var(--color-border-subtle); background: rgba(245,241,232,.84); backdrop-filter: blur(18px); }
.header-main { display: grid; grid-template-columns: 160px 1fr auto; gap: 28px; align-items: start; max-width: 1440px; margin: auto; }
.back-button, .ghost-button, .secondary-button, .danger-button { border: 1px solid var(--color-border); border-radius: 10px; background: var(--color-surface); color: var(--color-text-secondary); padding: 9px 13px; cursor: pointer; }
.eyebrow, .section-kicker { margin: 0 0 7px; color: var(--color-secondary); font-size: 10px; font-weight: 800; letter-spacing: .16em; }
h1, h2, h3, h4, p { margin-top: 0; } h1 { margin-bottom: 7px; font-size: clamp(32px,4vw,48px); font-weight: 600; letter-spacing: -.04em; } .subtitle { margin: 0; color: var(--color-text-secondary); }
.runtime-state { display: flex; align-items: center; gap: 8px; margin-top: 6px; padding: 9px 13px; border-radius: 999px; color: #527656; background: var(--color-secondary-ghost); font-size: 12px; font-weight: 700; }
.runtime-state span { width: 8px; height: 8px; border-radius: 50%; background: var(--color-secondary); } .runtime-state.warning { color: #a35f55; background: rgba(163,95,85,.1); }
.admin-main { max-width: 1440px; margin: auto; padding: 24px 28px 72px; }
.metric-grid { display: grid; grid-template-columns: repeat(4,1fr); gap: 14px; }
.metric-card { padding: 18px 20px; border: 1px solid var(--color-border-subtle); border-radius: 16px; background: rgba(251,250,246,.86); }
.metric-label { display: block; color: var(--color-text-secondary); font-size: 12px; } .metric-card strong { display: block; margin: 6px 0 4px; font-family: 'Noto Serif SC',serif; font-size: 30px; font-weight: 600; } .metric-card small { color: var(--color-text-muted); }
.metric-card.active strong { color: var(--color-primary); } .metric-card.success strong { color: var(--color-secondary); } .metric-card.review strong { color: var(--color-accent); }
.workspace-tabs { display: flex; align-items: center; gap: 8px; margin: 22px 0 16px; padding: 7px; border: 1px solid var(--color-border-subtle); border-radius: 14px; background: rgba(251,250,246,.72); }
.workspace-tabs > button { border: 0; border-radius: 9px; background: transparent; color: var(--color-text-secondary); padding: 10px 15px; cursor: pointer; font-weight: 700; }
.workspace-tabs > button.active { color: #fff; background: var(--color-primary); } .workspace-tabs button span { margin-left: 6px; opacity: .65; } .tab-actions { display: flex; gap: 8px; margin-left: auto; }
.primary-button { border: 0; border-radius: 10px; padding: 10px 16px; color: #fff; background: var(--color-primary); cursor: pointer; font-weight: 700; } button:disabled { opacity: .5; cursor: not-allowed; }
.page-error, .inline-error, .detail-error { color: #a35f55; } .page-error { padding: 11px 14px; border-radius: 10px; background: rgba(163,95,85,.08); }
.create-panel, .list-panel, .detail-panel, .data-panel, .fact-panel { border: 1px solid var(--color-border-subtle); border-radius: 18px; background: rgba(251,250,246,.9); }
.create-panel { margin-bottom: 16px; padding: 22px; } .panel-heading, .list-toolbar, .data-toolbar, .detail-header, .panel-title, .section-title-row { display: flex; justify-content: space-between; gap: 20px; align-items: center; }
.panel-heading h2, .list-toolbar h2, .data-toolbar h2, .detail-header h2 { margin: 0; font-size: 21px; } .panel-heading > span { color: var(--color-text-muted); font-size: 12px; }
.create-grid { display: grid; grid-template-columns: minmax(260px,1fr) 180px 140px; gap: 12px; margin-top: 18px; }
.field { display: grid; gap: 6px; } .field span, .field-title { color: var(--color-text-secondary); font-size: 12px; font-weight: 700; }
.field input, .field select, .filters input, .filters select, .source-row select { min-height: 42px; border: 1px solid var(--color-border); border-radius: 10px; outline: 0; background: var(--color-surface-warm); color: var(--color-text); padding: 9px 12px; }
.field input:focus, .field select:focus, .filters input:focus { border-color: var(--color-primary); box-shadow: 0 0 0 3px var(--color-primary-ghost); }
.platform-row { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-top: 16px; } .field-title { margin-right: 4px; }
.platform-chip { border: 1px solid var(--color-border); border-radius: 999px; background: var(--color-surface-warm); color: var(--color-text-secondary); padding: 7px 12px; cursor: pointer; } .platform-chip.selected { color: #fff; border-color: var(--color-primary); background: var(--color-primary); }
.create-footer { display: flex; align-items: center; gap: 14px; margin-top: 18px; } .check-field { display: flex; align-items: center; gap: 8px; color: var(--color-text-secondary); font-size: 13px; } .create-footer .primary-button { margin-left: auto; }
.task-layout, .data-layout { display: grid; grid-template-columns: minmax(0,1.6fr) minmax(340px,.8fr); gap: 16px; align-items: start; }
.list-panel, .data-panel { overflow: hidden; } .list-toolbar, .data-toolbar { padding: 18px 20px; border-bottom: 1px solid var(--color-border-subtle); } .filters { display: flex; gap: 8px; } .filters input { width: 210px; }
.task-table { display: grid; } .task-row { display: grid; grid-template-columns: 4px minmax(0,1fr) 54px auto 16px; gap: 14px; align-items: center; width: 100%; border: 0; border-bottom: 1px solid var(--color-border-subtle); background: transparent; color: inherit; padding: 15px 18px; text-align: left; cursor: pointer; }
.task-row:hover, .task-row.selected { background: var(--color-primary-subtle); } .status-rail { align-self: stretch; border-radius: 99px; background: #9aa29c; } .status-rail.running { background: var(--color-primary); } .status-rail.completed { background: var(--color-secondary); } .status-rail.failed { background: #a35f55; } .status-rail.partial_success { background: var(--color-accent); }
.task-main { display: grid; gap: 5px; min-width: 0; } .task-title { overflow: hidden; font-weight: 700; text-overflow: ellipsis; white-space: nowrap; } .task-meta { color: var(--color-text-muted); font-size: 11px; }
.progress-track { display: block; width: 100%; height: 4px; overflow: hidden; border-radius: 99px; background: var(--color-surface-muted); } .progress-track i { display: block; height: 100%; border-radius: inherit; background: var(--color-primary); transition: width .3s; } .progress-track.large { height: 7px; }
.task-counts { display: grid; text-align: center; } .task-counts strong { font-size: 16px; } .task-counts small { color: var(--color-text-muted); font-size: 10px; } .row-arrow { color: var(--color-text-muted); font-size: 22px; }
.status-badge { display: inline-flex; justify-content: center; border-radius: 999px; padding: 5px 9px; color: #64748b; background: rgba(100,116,139,.1); font-size: 11px; font-style: normal; font-weight: 700; white-space: nowrap; } .status-badge.running { color: var(--color-primary); background: var(--color-primary-ghost); } .status-badge.completed { color: #527656; background: var(--color-secondary-ghost); } .status-badge.failed { color: #a35f55; background: rgba(163,95,85,.1); } .status-badge.partial_success { color: #a15e35; background: var(--color-accent-ghost); }
.detail-panel { position: sticky; top: 14px; max-height: calc(100vh - 28px); padding: 20px; overflow: auto; } .detail-empty { padding: 80px 20px; color: var(--color-text-muted); text-align: center; } .detail-empty-icon { font-size: 40px; } .detail-empty h3 { margin: 12px 0 6px; color: var(--color-text); }
.detail-header { align-items: flex-start; } .detail-header h2 { max-width: 310px; } .detail-progress { margin: 20px 0; } .detail-progress > div { display: flex; justify-content: space-between; margin-bottom: 7px; color: var(--color-text-secondary); font-size: 12px; }
.detail-stat-grid { display: grid; grid-template-columns: repeat(4,1fr); gap: 7px; } .detail-stat-grid div { display: grid; gap: 2px; padding: 11px 6px; border-radius: 10px; background: var(--color-surface-warm); text-align: center; } .detail-stat-grid strong { font-size: 18px; } .detail-stat-grid span { color: var(--color-text-muted); font-size: 10px; }
.detail-actions { display: flex; gap: 8px; margin: 16px 0; } .danger-button { color: #a35f55; border-color: rgba(163,95,85,.25); } .secondary-button { color: var(--color-primary); }
.detail-section { margin-top: 22px; padding-top: 18px; border-top: 1px solid var(--color-border-subtle); } .detail-section h3 { margin: 0; font-size: 14px; } .section-title-row span, .panel-title span { color: var(--color-text-muted); font-size: 11px; }
.config-list { display: grid; gap: 8px; margin: 12px 0 0; } .config-list div { display: grid; grid-template-columns: 82px 1fr; gap: 10px; } .config-list dt { color: var(--color-text-muted); font-size: 11px; } .config-list dd { min-width: 0; margin: 0; overflow: hidden; color: var(--color-text-secondary); font-size: 11px; text-overflow: ellipsis; } .mono { font-family: monospace; }
.channel-grid { display: grid; grid-template-columns: repeat(2,minmax(0,1fr)); gap: 8px; margin-top: 11px; } .channel-card { padding: 10px; border: 1px solid rgba(82,118,86,.2); border-radius: 10px; background: var(--color-secondary-ghost); } .channel-card > div { display: flex; justify-content: space-between; gap: 8px; } .channel-card strong { font-size: 12px; } .channel-card em { color: #527656; font-size: 9px; font-style: normal; font-weight: 800; } .channel-card p { margin: 5px 0 3px; color: var(--color-text-secondary); font-family: monospace; font-size: 9px; } .channel-card small { color: var(--color-text-muted); font-size: 9px; } .channel-card > span { display: block; margin-top: 6px; color: #a15e35; font-size: 9px; line-height: 1.4; } .channel-card.degraded { border-color: rgba(161,94,53,.2); background: var(--color-accent-ghost); } .channel-card.degraded em { color: #a15e35; } .channel-card.failed { border-color: rgba(163,95,85,.22); background: rgba(163,95,85,.08); } .channel-card.failed em,.channel-card.failed > span { color: #a35f55; }
.item-list { display: grid; gap: 7px; margin-top: 11px; } .item-row { display: grid; grid-template-columns: 8px minmax(0,1fr) auto; gap: 9px; align-items: center; color: inherit; text-decoration: none; } .item-row > span:nth-child(2) { display: grid; min-width: 0; } .item-row small { overflow: hidden; color: var(--color-text-muted); text-overflow: ellipsis; white-space: nowrap; } .item-row em { color: var(--color-text-muted); font-size: 10px; } .item-status { width: 7px; height: 7px; border-radius: 50%; background: #94a3b8; } .item-status.completed { background: var(--color-secondary); } .item-status.failed { background: #a35f55; }
.event-list { display: grid; gap: 0; margin: 12px 0 0; padding: 0; list-style: none; } .event-list li { position: relative; display: grid; grid-template-columns: 12px 1fr; gap: 9px; padding-bottom: 14px; } .event-list li:not(:last-child)::before { position: absolute; top: 9px; bottom: 0; left: 4px; width: 1px; content: ''; background: var(--color-border); } .event-dot { z-index: 1; width: 9px; height: 9px; margin-top: 3px; border-radius: 50%; background: var(--color-secondary); } .event-list div { display: grid; gap: 2px; } .event-list strong { font-size: 11px; } .event-list small, .mini-empty { color: var(--color-text-muted); font-size: 10px; } .mini-empty { margin-top: 10px; }
.data-workspace > .data-toolbar { margin-bottom: 16px; border: 1px solid var(--color-border-subtle); border-radius: 16px; background: rgba(251,250,246,.86); } .data-panel, .fact-panel { overflow: hidden; } .panel-title { padding: 17px 19px; border-bottom: 1px solid var(--color-border-subtle); } .panel-title h3 { margin: 0; }
.source-table { display: grid; } .source-row { display: grid; grid-template-columns: 38px minmax(0,1fr) auto 120px; gap: 13px; align-items: start; padding: 16px 18px; border-bottom: 1px solid var(--color-border-subtle); } .source-icon { display: grid; width: 36px; height: 36px; place-items: center; border-radius: 10px; color: var(--color-primary); background: var(--color-primary-ghost); font-weight: 800; } .source-icon.video { color: #a35f55; background: rgba(163,95,85,.09); } .source-icon.social { color: #a15e35; background: var(--color-accent-ghost); }
.source-main { min-width: 0; } .source-main a { display: block; overflow: hidden; color: var(--color-text); font-weight: 700; text-decoration: none; text-overflow: ellipsis; white-space: nowrap; } .source-main > span { display: block; margin-top: 3px; color: var(--color-text-muted); font-size: 10px; } .source-main p { display: -webkit-box; margin: 8px 0 0; overflow: hidden; color: var(--color-text-secondary); font-size: 11px; line-height: 1.55; -webkit-box-orient: vertical; -webkit-line-clamp: 2; }
.source-state { border-radius: 999px; padding: 4px 8px; color: #527656; background: var(--color-secondary-ghost); font-size: 10px; font-weight: 700; } .source-state.archived { color: #64748b; background: rgba(100,116,139,.1); } .source-state.broken { color: #a35f55; background: rgba(163,95,85,.1); } .source-row select { min-height: 34px; padding: 6px 8px; font-size: 11px; }
.fact-list { display: grid; gap: 10px; padding: 12px; max-height: 760px; overflow: auto; } .fact-card { padding: 13px; border: 1px solid var(--color-border-subtle); border-radius: 12px; background: var(--color-surface-warm); } .fact-head { display: flex; justify-content: space-between; } .fact-head > span { color: var(--color-primary); font-size: 10px; font-weight: 800; } .fact-head em { border-radius: 99px; padding: 3px 7px; color: #a15e35; background: var(--color-accent-ghost); font-size: 9px; font-style: normal; } .fact-head em.accepted { color: #527656; background: var(--color-secondary-ghost); } .fact-card h4 { margin: 10px 0 4px; font-size: 14px; } .fact-card p { margin: 0; color: var(--color-text-secondary); font-size: 11px; }
.confidence { display: grid; grid-template-columns: 1fr auto; gap: 8px; align-items: center; margin-top: 11px; color: var(--color-text-muted); font-size: 9px; } .confidence > span { height: 4px; overflow: hidden; border-radius: 99px; background: var(--color-surface-muted); } .confidence i { display: block; height: 100%; background: var(--color-secondary); }
.fact-actions { display: flex; gap: 6px; margin-top: 11px; } .fact-actions button { flex: 1; border: 1px solid var(--color-border); border-radius: 7px; background: var(--color-surface); color: var(--color-text-secondary); padding: 5px; cursor: pointer; font-size: 10px; }
.empty-block { padding: 48px 20px; color: var(--color-text-muted); text-align: center; }
.panel-enter-active,.panel-leave-active { transition: .2s; } .panel-enter-from,.panel-leave-to { opacity: 0; transform: translateY(-8px); }
@media (max-width: 1000px) { .header-main { grid-template-columns: 1fr auto; } .back-button { grid-column: 1/-1; justify-self: start; } .task-layout,.data-layout { grid-template-columns: 1fr; } .detail-panel { position: static; max-height: none; } .metric-grid { grid-template-columns: repeat(2,1fr); } }
@media (max-width: 680px) { .admin-header,.admin-main { padding-left: 14px; padding-right: 14px; } .header-main { grid-template-columns: 1fr; } .runtime-state { justify-self: start; } .metric-grid { grid-template-columns: 1fr 1fr; gap: 8px; } .workspace-tabs { flex-wrap: wrap; } .tab-actions { width: 100%; margin-left: 0; } .create-grid { grid-template-columns: 1fr; } .create-footer,.list-toolbar,.data-toolbar { align-items: stretch; flex-direction: column; } .filters { flex-direction: column; } .filters input { width: auto; } .task-row { grid-template-columns: 4px minmax(0,1fr) auto; } .task-counts,.row-arrow { display: none; } .source-row { grid-template-columns: 36px minmax(0,1fr); } .source-state,.source-row select { grid-column: 2; justify-self: start; } }
</style>
