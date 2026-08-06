<template>
  <div class="crawl-page">
    <!-- Cinematic Hero -->
    <header class="crawl-hero">
      <div class="hero-texture"></div>
      <div class="hero-grid-overlay"></div>
      <div class="hero-content">
        <button class="back-btn" @click="$router.push('/')">
          <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
            <path d="M19 12H5M12 19l-7-7 7-7"/>
          </svg>
          返回
        </button>
        <div class="hero-eyebrow">内容发现</div>
        <h1 class="hero-title">搜索发现</h1>
        <p class="hero-subtitle">通过 SearXNG 搜索多平台旅行内容，自动提取结构化信息</p>
        <div class="hero-rule"></div>
      </div>
    </header>

    <div class="crawl-body">
      <!-- Info Bar -->
      <div class="status-bar">
        <div class="status-item">
          <span class="status-dot ok"></span>
          <span class="status-label">SearXNG 搜索引擎</span>
        </div>
        <span class="status-sep">·</span>
        <span class="status-label">后端代理模式</span>
      </div>

      <!-- Search Card -->
      <div class="card control-card">
        <div class="card-accent blue"></div>
        <div class="card-body">
          <h2 class="section-title">搜索配置</h2>

          <div class="form-grid">
            <!-- Query Input -->
            <div class="form-group">
              <label class="form-label">搜索关键词</label>
              <input
                v-model="form.query"
                type="text"
                class="form-input"
                placeholder="例如：川西自驾攻略"
                @keydown.enter="startDiscover"
              />
            </div>

            <!-- Platform Multi-Select Chips -->
            <div class="form-group">
              <label class="form-label">目标平台</label>
              <div class="platform-chips">
                <button
                  v-for="p in platformOptions"
                  :key="p.value"
                  class="platform-chip"
                  :class="{ active: form.platforms.includes(p.value) }"
                  @click="togglePlatform(p.value)"
                >
                  {{ p.label }}
                </button>
              </div>
            </div>

            <!-- Time Range Chips -->
            <div class="form-group">
              <label class="form-label">时间范围</label>
              <div class="platform-chips">
                <button
                  v-for="t in timeRangeOptions"
                  :key="t.value"
                  class="platform-chip"
                  :class="{ active: form.time_range === t.value }"
                  @click="form.time_range = t.value"
                >
                  {{ t.label }}
                </button>
              </div>
            </div>
          </div>

          <!-- Advanced Options Toggle -->
          <button class="expand-toggle" @click="showAdvanced = !showAdvanced">
            <svg viewBox="0 0 16 16" width="12" height="12" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round">
              <path d="M4 6l4 4 4-4"/>
            </svg>
            {{ showAdvanced ? '收起高级选项' : '展开高级选项' }}
          </button>

          <div v-if="showAdvanced" class="advanced-panel">
            <div class="form-row">
              <div class="form-group" style="flex: 1">
                <label class="form-label">最大结果数: {{ form.max_results }}</label>
                <input type="range" v-model.number="form.max_results" min="1" max="100" class="form-range" />
                <div class="range-labels">
                  <span>1</span>
                  <span>100</span>
                </div>
              </div>
              <div class="form-group toggles">
                <label class="toggle-label">
                  <input type="checkbox" v-model="form.extract_facts" /> LLM 结构化提取
                </label>
              </div>
            </div>
          </div>

          <!-- Action Bar -->
          <div class="action-bar">
            <button
              v-if="!searching"
              class="btn btn-primary"
              :disabled="!canSearch"
              @click="startDiscover"
            >
              <svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
                <circle cx="7" cy="7" r="5"/>
                <line x1="11" y1="11" x2="14" y2="14"/>
              </svg>
              开始搜索
            </button>

            <div v-if="searching" class="status-inline searching">
              <span class="spinner-sm"></span>
              <span>正在搜索...</span>
            </div>

            <div v-if="searchError" class="status-inline error">
              错误: {{ searchError }}
            </div>
          </div>
        </div>
      </div>

      <!-- Task accepted -->
      <Transition name="results">
        <div v-if="discoverResult" class="card results-card">
          <div class="card-accent green"></div>
          <div class="card-body">
            <h2 class="section-title">本次搜索任务</h2>

            <div class="results-grid">
              <div class="result-stat">
                <div class="result-value accent">{{ discoverResult.progress }}%</div>
                <div class="result-label">当前进度</div>
              </div>
              <div class="result-stat">
                <div class="result-value">{{ statusLabel(discoverResult.status) }}</div>
                <div class="result-label">任务状态</div>
              </div>
            </div>

            <div class="result-actions">
              <button class="btn btn-secondary" @click="$router.push('/discover/content')">
                查看内容来源
              </button>
              <span class="task-id-label">
                任务: <code>{{ discoverResult.id }}</code>
              </span>
            </div>
          </div>
        </div>
      </Transition>

      <!-- Task History -->
      <div class="tasks-section">
        <h2 class="section-heading">采集任务记录</h2>

        <div v-if="tasksLoading" class="loading-state">
          <div class="loading-spinner"></div>
          <p class="loading-text">加载任务列表...</p>
        </div>

        <div v-else-if="tasks.length === 0" class="empty-state">
          <div class="empty-icon-wrap">
            <svg viewBox="0 0 48 48" width="48" height="48" fill="none" stroke="currentColor" stroke-width="1.5" opacity="0.4">
              <rect x="8" y="4" width="32" height="40" rx="3"/><line x1="16" y1="14" x2="32" y2="14"/><line x1="16" y1="22" x2="28" y2="22"/>
            </svg>
          </div>
          <h3 class="empty-heading">暂无采集任务</h3>
          <p class="empty-sub">执行搜索发现后，任务记录将显示在这里</p>
        </div>

        <div v-else class="task-list">
          <div v-for="task in tasks" :key="task.id" class="task-card">
            <div class="task-info">
              <div class="task-name">{{ task.name }}</div>
              <div class="task-meta">
                <span class="task-type">{{ task.task_type }}</span>
                <span v-if="task.target_platform" class="task-platform">{{ task.target_platform }}</span>
                <span class="task-time">{{ formatTaskTime(task.created_at) }}</span>
              </div>
              <div v-if="task.error_message" class="task-error">{{ task.error_message }}</div>
              <div v-if="task.result_summary" class="task-summary">{{ task.result_summary }}</div>
              <div class="task-progress"><i :style="{ width: `${task.progress}%` }"></i></div>
            </div>
            <div class="task-card-actions">
              <div class="task-status-badge" :class="task.status">
                <span v-if="task.status === 'running'" class="spinner-sm"></span>
                {{ statusLabel(task.status) }} · {{ task.stage }}
              </div>
              <button v-if="task.status === 'pending' || task.status === 'running'" type="button" @click="cancelTask(task.id)">取消</button>
              <button v-else-if="task.status === 'failed' || task.status === 'partial_success' || task.status === 'cancelled'" type="button" @click="retryTask(task.id)">重试失败项</button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, onUnmounted } from 'vue'
import { contentApi, streamCollectionTaskEvents } from '@/api'
import type { CollectionTask, CollectionTaskEvent } from '@/types'

// ── Platform Options ──
const platformOptions = [
  { value: 'xhs', label: '小红书' },
  { value: 'zhihu', label: '知乎' },
  { value: 'bili', label: 'B站' },
  { value: 'dy', label: '抖音' },
  { value: 'wb', label: '微博' },
  { value: 'ks', label: '快手' },
  { value: 'tieba', label: '贴吧' },
]

const timeRangeOptions = [
  { value: '', label: '不限' },
  { value: 'day', label: '最近一天' },
  { value: 'week', label: '最近一周' },
  { value: 'month', label: '最近一月' },
  { value: 'year', label: '最近一年' },
]

// ── State ──
const form = reactive({
  query: '',
  platforms: platformOptions.map(p => p.value),
  time_range: '',
  max_results: 20,
  extract_facts: true,
})

const showAdvanced = ref(false)
const searching = ref(false)
const searchError = ref('')
const discoverResult = ref<CollectionTask | null>(null)

const tasks = ref<CollectionTask[]>([])
const tasksLoading = ref(true)

let refreshTimer: ReturnType<typeof setInterval> | null = null
let eventAbort: AbortController | null = null
const latestEventId = ref(0)
let watchedTaskId: string | null = null

// ── Computed ──
const canSearch = computed(() => form.query.trim().length > 0 && form.platforms.length > 0 && !searching.value)

// ── Helpers ──
function togglePlatform(value: string) {
  const idx = form.platforms.indexOf(value)
  if (idx >= 0) {
    form.platforms.splice(idx, 1)
  } else {
    form.platforms.push(value)
  }
}

function statusLabel(status: string): string {
  const map: Record<string, string> = {
    pending: '等待中',
    running: '运行中',
    completed: '已完成',
    partial_success: '部分完成',
    failed: '失败',
    cancelled: '已取消',
  }
  return map[status] ?? status
}

function formatTaskTime(iso: string | null): string {
  if (!iso) return '--'
  const d = new Date(iso)
  const month = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  const hour = String(d.getHours()).padStart(2, '0')
  const min = String(d.getMinutes()).padStart(2, '0')
  return `${month}-${day} ${hour}:${min}`
}

// ── Actions ──
async function startDiscover() {
  if (!canSearch.value) return
  searching.value = true
  searchError.value = ''
  discoverResult.value = null

  try {
    const params: Parameters<typeof contentApi.discover>[0] = {
      query: form.query.trim(),
      max_results: form.max_results,
      extract_facts: form.extract_facts,
    }
    if (form.platforms.length > 0 && form.platforms.length < platformOptions.length) {
      params.platforms = [...form.platforms]
    }
    if (form.time_range) {
      params.time_range = form.time_range
    }

    const { data } = await contentApi.discover(params)
    discoverResult.value = data
    await fetchTasks()
    startRefresh()
    watchTask(data.id)
  } catch (e: unknown) {
    const msg = e instanceof Error ? e.message : '搜索请求失败'
    searchError.value = msg
  } finally {
    searching.value = false
  }
}

function watchTask(taskId: string) {
  if (watchedTaskId !== taskId) latestEventId.value = 0
  watchedTaskId = taskId
  eventAbort?.abort()
  eventAbort = new AbortController()
  void streamCollectionTaskEvents(
    taskId,
    (event: CollectionTaskEvent) => {
      latestEventId.value = event.id
      void fetchTasks()
    },
    { afterId: latestEventId.value, signal: eventAbort.signal },
  ).catch((error: unknown) => {
    if (!(error instanceof DOMException && error.name === 'AbortError')) startRefresh()
  })
}

async function cancelTask(taskId: string) {
  await contentApi.cancelCollectionTask(taskId)
  await fetchTasks()
}

async function retryTask(taskId: string) {
  const { data } = await contentApi.retryCollectionTask(taskId)
  discoverResult.value = data
  await fetchTasks()
  watchTask(data.id)
}

async function fetchTasks() {
  try {
    const { data } = await contentApi.listCollectionTasks()
    tasks.value = data ?? []
    if (discoverResult.value) {
      const latest = tasks.value.find(task => task.id === discoverResult.value?.id)
      if (latest) discoverResult.value = latest
    }
  } catch {
    tasks.value = []
  } finally {
    tasksLoading.value = false
  }
}

function hasRunningTasks(): boolean {
  return tasks.value.some(t => t.status === 'running' || t.status === 'pending')
}

function startRefresh() {
  if (refreshTimer) return
  refreshTimer = setInterval(async () => {
    await fetchTasks()
    if (!hasRunningTasks()) {
      stopRefresh()
    }
  }, 5000)
}

function stopRefresh() {
  if (refreshTimer) {
    clearInterval(refreshTimer)
    refreshTimer = null
  }
}

// ── Lifecycle ──
onMounted(async () => {
  await fetchTasks()
  if (hasRunningTasks()) {
    startRefresh()
    const active = tasks.value.find(task => task.status === 'running' || task.status === 'pending')
    if (active) watchTask(active.id)
  }
})

onUnmounted(() => {
  stopRefresh()
  eventAbort?.abort()
})
</script>

<style scoped>
/* ═══ Page variables ═══ */
.crawl-page {
  /* Brand colors come from global.css. Keep only states that are local to
     this page; overriding the global text colors here made the later light
     theme render white input text on a warm-white field. */
  --color-danger: #ef4444;
  --color-danger-ghost: rgba(239, 68, 68, 0.08);
  --color-success: #22c55e;
  font-family: 'Inter', system-ui, -apple-system, sans-serif;
  color: var(--color-text);
  min-height: 100vh;
  background: var(--color-bg);
}

/* ═══ Hero ═══ */
.crawl-hero {
  position: relative;
  padding: 36px 24px 48px;
  background: linear-gradient(175deg, #0f172a 0%, #1e293b 100%);
  overflow: hidden;
}
.hero-texture {
  position: absolute; inset: 0;
  background: radial-gradient(ellipse 60% 50% at 20% 80%, rgba(59,130,246,.07) 0%, transparent 70%),
              radial-gradient(ellipse 50% 40% at 80% 20%, rgba(139,92,246,.05) 0%, transparent 70%);
}
.hero-grid-overlay {
  position: absolute; inset: 0; opacity: .03;
  background-image: linear-gradient(rgba(255,255,255,.1) 1px, transparent 1px),
                    linear-gradient(90deg, rgba(255,255,255,.1) 1px, transparent 1px);
  background-size: 40px 40px;
}
.hero-content { position: relative; max-width: 680px; margin: 0 auto; }
.back-btn {
  display: inline-flex; align-items: center; gap: 5px;
  background: none; border: 1px solid var(--color-border); color: var(--color-text-secondary);
  padding: 5px 12px; border-radius: 100px; font-size: 12px; cursor: pointer;
  margin-bottom: 20px; transition: color .2s, border-color .2s;
}
.back-btn:hover { color: var(--color-primary); border-color: var(--color-primary); }
.hero-eyebrow {
  font-size: 10px; font-weight: 700; letter-spacing: .15em; color: var(--color-primary);
  margin-bottom: 8px; opacity: .8;
}
.hero-title { font-size: 32px; font-weight: 800; letter-spacing: -.03em; margin: 0 0 6px; }
.hero-subtitle { font-size: 15px; color: var(--color-text-secondary); margin: 0 0 20px; line-height: 1.5; }
.hero-rule { width: 48px; height: 2px; background: var(--color-primary); border-radius: 1px; opacity: .5; }

/* ═══ Body ═══ */
.crawl-body { max-width: 740px; margin: 0 auto; padding: 0 20px 60px; }

/* ═══ Status Bar ═══ */
.status-bar {
  display: flex; align-items: center; gap: 10px; flex-wrap: wrap;
  padding: 14px 18px; background: var(--color-surface);
  border-radius: var(--radius-lg); border: 1px solid var(--color-border);
  margin-bottom: 16px;
}
.status-item { display: flex; align-items: center; gap: 7px; }
.status-dot { width: 8px; height: 8px; border-radius: 50%; }
.status-dot.ok { background: var(--color-success); box-shadow: 0 0 6px rgba(34,197,94,.4); }
.status-dot.err { background: #ef4444; box-shadow: 0 0 6px rgba(239,68,68,.4); }
.status-label { font-size: 13px; color: var(--color-text-secondary); }
.status-sep { font-size: 13px; color: var(--color-text-muted); }

/* ═══ Card ═══ */
.card {
  background: var(--color-surface); border-radius: var(--radius-lg);
  border: 1px solid var(--color-border); overflow: hidden;
  box-shadow: var(--shadow-sm); margin-bottom: 16px;
}
.card-accent { height: 3px; }
.card-accent.blue { background: var(--color-primary); }
.card-accent.green { background: var(--color-secondary); }
.card-body { padding: 22px 24px; }
.section-title { font-size: 16px; font-weight: 700; margin: 0 0 16px; letter-spacing: -.01em; }

/* ═══ Form ═══ */
.form-grid { display: flex; flex-direction: column; gap: 14px; }
.form-group { display: flex; flex-direction: column; gap: 6px; }
.form-label { font-size: 12px; font-weight: 600; color: var(--color-text-secondary); letter-spacing: .02em; }
.form-input {
  background: var(--color-bg); border: 1px solid var(--color-border);
  color: var(--color-text); padding: 10px 14px; border-radius: var(--radius-sm);
  caret-color: var(--color-primary);
  -webkit-text-fill-color: var(--color-text);
  font-size: 14px; font-family: inherit; outline: none;
  transition: border-color .2s;
}
.form-input:focus { border-color: var(--color-primary); }
.form-input::placeholder {
  color: var(--color-text-muted);
  -webkit-text-fill-color: var(--color-text-muted);
  opacity: 1;
}
.form-input:-webkit-autofill,
.form-input:-webkit-autofill:hover,
.form-input:-webkit-autofill:focus {
  -webkit-text-fill-color: var(--color-text);
  caret-color: var(--color-primary);
  box-shadow: 0 0 0 1000px var(--color-surface-warm) inset;
}

.platform-chips { display: flex; flex-wrap: wrap; gap: 8px; }
.platform-chip {
  padding: 6px 14px; border-radius: 100px; font-size: 13px;
  background: var(--color-bg); border: 1px solid var(--color-border);
  color: var(--color-text-secondary); cursor: pointer;
  transition: all .2s;
}
.platform-chip:hover { border-color: var(--color-primary); color: var(--color-text); }
.platform-chip.active {
  background: var(--color-primary-ghost); border-color: var(--color-primary);
  color: var(--color-primary); font-weight: 600;
}

.form-row { display: flex; gap: 20px; align-items: flex-start; }
.form-range { width: 100%; accent-color: var(--color-primary); }
.range-labels {
  display: flex; justify-content: space-between;
  font-size: 10px; color: var(--color-text-muted); margin-top: 2px;
}
.toggles { display: flex; gap: 16px; padding-top: 6px; }
.toggle-label {
  display: flex; align-items: center; gap: 6px;
  font-size: 13px; color: var(--color-text-secondary); cursor: pointer;
}

.expand-toggle {
  display: flex; align-items: center; gap: 5px;
  background: none; border: none; color: var(--color-text-secondary);
  font-size: 12px; cursor: pointer; padding: 8px 0; margin-top: 4px;
}
.expand-toggle:hover { color: var(--color-primary); }

.advanced-panel {
  margin-top: 8px; padding: 14px; background: var(--color-bg);
  border-radius: var(--radius-sm); border: 1px solid var(--color-border);
  display: flex; flex-direction: column; gap: 12px;
}

/* ═══ Buttons ═══ */
.action-bar { display: flex; align-items: center; gap: 14px; margin-top: 18px; }
.btn {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 10px 20px; border-radius: var(--radius-sm); font-size: 14px;
  font-weight: 600; border: none; cursor: pointer;
  transition: opacity .2s, transform .1s;
}
.btn:active { transform: scale(.97); }
.btn:disabled { opacity: .4; cursor: not-allowed; }
.btn-primary { background: var(--color-primary); color: #fff; }
.btn-secondary {
  background: var(--color-primary-ghost); color: var(--color-primary);
  border: 1px solid rgba(59, 130, 246, 0.2);
}
.btn-secondary:hover { background: rgba(59, 130, 246, 0.15); }

.status-inline { display: flex; align-items: center; gap: 8px; font-size: 13px; }
.status-inline.searching { color: var(--color-primary); }
.status-inline.error { color: var(--color-danger); }

.spinner-sm {
  width: 14px; height: 14px; border: 2px solid var(--color-border);
  border-top-color: var(--color-primary); border-radius: 50%;
  animation: spin .7s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }

/* ═══ Results Card ═══ */
.results-grid {
  display: flex; gap: 24px; margin-bottom: 18px;
}
.result-stat { text-align: left; }
.result-value {
  font-size: 28px; font-weight: 800; color: var(--color-success);
  letter-spacing: -.02em; line-height: 1.1;
}
.result-value.accent { color: var(--color-accent); }
.result-value.danger { color: var(--color-danger); }
.result-label {
  font-size: 12px; color: var(--color-text-secondary);
  margin-top: 4px; font-weight: 500;
}

.result-actions {
  display: flex; align-items: center; gap: 16px;
  padding-top: 14px; border-top: 1px solid var(--color-border);
}
.task-id-label {
  font-size: 12px; color: var(--color-text-muted);
}
.task-id-label code {
  font-family: 'SF Mono', 'Fira Code', monospace;
  font-size: 11px; background: var(--color-bg);
  padding: 2px 8px; border-radius: 4px;
  color: var(--color-text-secondary);
}

/* Results transition */
.results-enter-active { transition: all .35s cubic-bezier(.4,0,.2,1); }
.results-leave-active { transition: all .2s ease; }
.results-enter-from { opacity: 0; transform: translateY(12px); }
.results-leave-to { opacity: 0; }

/* ═══ Tasks Section ═══ */
.tasks-section { margin-top: 28px; }
.section-heading {
  font-size: 14px; font-weight: 700; color: var(--color-text-secondary);
  letter-spacing: .02em; margin: 0 0 12px;
}

.task-list { display: flex; flex-direction: column; gap: 6px; }
.task-card {
  display: flex; align-items: center; gap: 14px;
  padding: 14px 16px; background: var(--color-surface);
  border: 1px solid var(--color-border); border-radius: var(--radius-sm);
  transition: border-color .2s;
}
.task-card:hover { border-color: var(--color-primary); }
.task-info { flex: 1; min-width: 0; }
.task-name { font-size: 13px; font-weight: 600; color: var(--color-text); }
.task-meta {
  display: flex; gap: 8px; flex-wrap: wrap;
  font-size: 11px; color: var(--color-text-muted); margin-top: 3px;
}
.task-type, .task-platform {
  background: var(--color-bg); padding: 1px 7px;
  border-radius: 4px; font-size: 10px;
}
.task-time { font-size: 11px; }
.task-error {
  font-size: 11px; color: var(--color-danger); margin-top: 4px;
  line-height: 1.4;
}
.task-summary {
  font-size: 11px; color: var(--color-text-secondary); margin-top: 3px;
  line-height: 1.4;
}

.task-status-badge {
  display: inline-flex; align-items: center; gap: 5px;
  font-size: 11px; font-weight: 600; padding: 4px 10px;
  border-radius: 100px; flex-shrink: 0; white-space: nowrap;
}
.task-status-badge.pending { background: rgba(100,116,139,.1); color: #94a3b8; }
.task-status-badge.running { background: rgba(59,130,246,.1); color: #60a5fa; }
.task-status-badge.completed { background: rgba(34,197,94,.1); color: #34d399; }
.task-status-badge.failed { background: rgba(239,68,68,.1); color: #f87171; }
.task-status-badge.partial_success { background: rgba(245,158,11,.12); color: #d97706; }
.task-status-badge.cancelled { background: rgba(100,116,139,.1); color: #64748b; }
.task-status-badge .spinner-sm { width: 10px; height: 10px; border-width: 1.5px; }
.task-progress { width: min(360px, 100%); height: 4px; margin-top: 8px; overflow: hidden; border-radius: 999px; background: rgba(100,116,139,.16); }
.task-progress i { display: block; height: 100%; border-radius: inherit; background: var(--color-primary); transition: width .25s ease; }
.task-card-actions { display: grid; justify-items: end; gap: 8px; }
.task-card-actions button { padding: 5px 9px; border: 1px solid var(--color-border); border-radius: 8px; background: transparent; color: var(--color-text-secondary); cursor: pointer; }

/* ═══ Loading ═══ */
.loading-state {
  text-align: center; padding: 40px 20px;
  color: var(--color-text-secondary);
}
.loading-spinner {
  width: 24px; height: 24px; border: 2.5px solid var(--color-border);
  border-top-color: var(--color-primary); border-radius: 50%;
  margin: 0 auto 12px; animation: spin .7s linear infinite;
}
.loading-text { font-size: 13px; }

/* ═══ Empty ═══ */
.empty-state { text-align: center; padding: 50px 20px; }
.empty-icon-wrap { margin-bottom: 16px; color: var(--color-text-secondary); }
.empty-heading { font-size: 17px; font-weight: 600; margin: 0 0 6px; }
.empty-sub { font-size: 13px; color: var(--color-text-secondary); margin: 0; }

/* ═══ Responsive ═══ */
@media (max-width: 480px) {
  .crawl-hero { padding: 28px 16px 40px; }
  .hero-title { font-size: 26px; }
  .crawl-body { padding: 0 12px 40px; }
  .card-body { padding: 16px 14px; }
  .form-row { flex-direction: column; gap: 12px; }
  .action-bar { flex-direction: column; align-items: stretch; }
  .result-actions { flex-direction: column; align-items: flex-start; gap: 10px; }
  .results-grid { gap: 16px; }
  .result-value { font-size: 22px; }
  .task-card { flex-direction: column; align-items: flex-start; gap: 8px; }
  .task-status-badge { align-self: flex-end; }
}
/* ── Brand v1 ── */
.crawl-page {
  background: radial-gradient(circle at 88% 4%, rgba(102, 139, 104, 0.10), transparent 28%), var(--color-bg);
}
.crawl-hero { padding: 36px 24px 28px; background: transparent; color: var(--color-text); }
.hero-texture, .hero-grid-overlay { display: none; }
.hero-content, .crawl-body { max-width: 960px; }
.back-btn {
  min-height: 38px;
  padding: 8px 13px;
  background: rgba(251, 250, 246, 0.74);
  border: 1px solid var(--color-border);
  border-radius: 12px;
  color: var(--color-text-secondary);
}
.back-btn:hover { background: var(--color-surface); color: var(--color-primary); border-color: rgba(35, 76, 90, 0.3); }
.hero-eyebrow { margin-top: 32px; color: var(--color-secondary); letter-spacing: 0.16em; }
.hero-title { font-size: clamp(38px, 6vw, 56px); font-weight: 600; color: var(--color-text); letter-spacing: -0.04em; }
.hero-subtitle { font-size: 16px; color: var(--color-text-secondary); }
.hero-rule { background: var(--color-secondary); }
.crawl-body { padding: 14px 24px 72px; }
.status-bar { background: var(--color-secondary-ghost); border-color: rgba(102, 139, 104, 0.18); border-radius: 14px; }
.status-dot.ok { background: var(--color-secondary); box-shadow: none; }
.card {
  background: rgba(251, 250, 246, 0.92);
  border: 1px solid var(--color-border-subtle);
  border-radius: 20px;
  box-shadow: none;
  overflow: hidden;
}
.card-accent { display: none; }
.card-body { padding: 28px; }
.section-title, .section-heading {
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  color: var(--color-text);
  font-size: 22px;
  font-weight: 600;
}
.form-input { min-height: 46px; padding: 11px 14px; background: var(--color-surface-warm); border-color: var(--color-border); border-radius: 12px; }
.form-input:focus { border-color: rgba(35, 76, 90, 0.55); box-shadow: 0 0 0 3px var(--color-primary-ghost); }
.platform-chip { min-height: 38px; padding: 8px 13px; background: var(--color-surface-warm); border-color: var(--color-border); border-radius: 999px; }
.platform-chip.active { background: var(--color-primary); border-color: var(--color-primary); color: #fff; box-shadow: none; }
.advanced-panel { background: var(--color-surface-warm); border-color: var(--color-border-subtle); border-radius: 14px; }
.btn { min-height: 42px; padding: 10px 18px; border-radius: 12px; }
.btn-primary { background: var(--color-primary); }
.btn-secondary { background: var(--color-primary-ghost); color: var(--color-primary); }
.btn-secondary:hover { background: rgba(35, 76, 90, 0.14); }
.results-grid { background: var(--color-surface-warm); border-radius: 16px; }
.task-list { gap: 10px; }
.task-card { padding: 16px 18px; background: rgba(251, 250, 246, 0.82); border-color: var(--color-border-subtle); border-radius: 15px; }
.task-card:hover { border-color: rgba(102, 139, 104, 0.38); }
.task-status-badge.completed { background: var(--color-secondary-ghost); color: #527656; }
.empty-state { background: rgba(251, 250, 246, 0.62); border: 1px solid var(--color-border-subtle); border-radius: 20px; }
@media (max-width: 640px) {
  .crawl-hero, .crawl-body { padding-left: 16px; padding-right: 16px; }
  .card-body { padding: 22px 18px; }
}
</style>
