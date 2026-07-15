<template>
  <div class="trips-page">
    <!-- 顶部横幅 -->
    <header class="trips-hero">
      <div class="hero-bg"></div>
      <div class="hero-content">
        <button class="back-btn" @click="$router.push('/')">
          <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
            <path d="M19 12H5M12 19l-7-7 7-7"/>
          </svg>
          返回对话
        </button>
        <h1 class="hero-title">我的行程</h1>
        <p class="hero-sub">管理你的所有自驾行程</p>
      </div>
    </header>

    <!-- 行程卡片列表 -->
    <div class="trips-body">
      <div v-if="loading" class="loading-state">
        <div class="loading-spinner"></div>
        <p>正在加载行程...</p>
      </div>

      <div v-else-if="trips.length === 0" class="empty-state">
        <img class="empty-icon" src="/brand/aiyou-mark.png" alt="" />
        <h3>还没有行程</h3>
        <p>回到对话页面，告诉 AI 你的自驾计划，开始第一次旅行规划。</p>
        <button class="empty-btn" @click="$router.push('/')">开始规划</button>
      </div>

      <div v-else class="trips-grid">
        <div
          v-for="trip in trips"
          :key="trip.id"
          class="trip-card"
          @click="$router.push(`/trip/${trip.id}`)"
        >
          <div class="card-header">
            <div class="card-route">
              <span class="route-origin">
                <span class="point-dot"></span>
                {{ trip.origin_name }}
              </span>
              <span class="route-arrow">
                <svg viewBox="0 0 24 8" width="28" height="8"><line x1="0" y1="4" x2="18" y2="4" stroke="#94a3b8" stroke-width="1.5"/><polygon points="18,1 24,4 18,7" fill="#94a3b8"/></svg>
              </span>
              <span class="route-dest">
                <span class="point-dot dest"></span>
                {{ trip.destination_name }}
              </span>
            </div>
          </div>
          <div class="card-body">
            <h3 class="card-title">{{ trip.title }}</h3>
            <div class="card-meta">
              <span v-if="trip.start_date" class="meta-item">日期 · {{ trip.start_date }} — {{ trip.end_date }}</span>
              <span v-if="trip.total_distance_km" class="meta-item">里程 · {{ trip.total_distance_km }} km</span>
            </div>
          </div>
          <div class="card-footer">
            <span class="status-badge" :class="trip.status">{{ statusLabel(trip.status) }}</span>
            <span class="card-time">{{ formatDate(trip.created_at) }}</span>
          </div>
        </div>
      </div>
    </div>

    <!-- 浮动新建按钮 -->
    <button class="fab" @click="$router.push('/')" title="新建行程">
      <svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
        <line x1="12" y1="5" x2="12" y2="19"/>
        <line x1="5" y1="12" x2="19" y2="12"/>
      </svg>
    </button>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { tripApi } from '@/api'
import type { Trip } from '@/types'

const trips = ref<Trip[]>([])
const loading = ref(true)

onMounted(async () => {
  try {
    const { data } = await tripApi.list()
    trips.value = data
  } catch (e) {
    console.error('Failed to load trips:', e)
  } finally {
    loading.value = false
  }
})

function statusLabel(status: string) {
  const map: Record<string, string> = { draft: '草稿', confirmed: '已确认', ongoing: '进行中', completed: '已完成' }
  return map[status] || status
}

function formatDate(dateStr: string | null): string {
  if (!dateStr) return ''
  const d = new Date(dateStr)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}
</script>

<style scoped>
.trips-page {
  min-height: 100vh;
  background: var(--color-bg);
}

/* ── Hero ── */
.trips-hero {
  position: relative;
  padding: 32px;
  background: linear-gradient(135deg, #0f172a 0%, #1e3a5f 50%, #1a4a3a 100%);
  color: #fff;
  overflow: hidden;
}
.hero-bg {
  position: absolute;
  inset: 0;
  background:
    radial-gradient(circle at 30% 70%, rgba(255,107,53,0.1) 0%, transparent 50%),
    radial-gradient(circle at 70% 30%, rgba(74,154,245,0.1) 0%, transparent 50%);
  pointer-events: none;
}
.hero-content {
  position: relative;
  max-width: 800px;
  margin: 0 auto;
}
.back-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  background: rgba(255,255,255,0.1);
  border: none;
  color: rgba(255,255,255,0.8);
  padding: 6px 12px;
  border-radius: 6px;
  font-size: 13px;
  cursor: pointer;
  margin-bottom: 16px;
  transition: var(--transition);
}
.back-btn:hover {
  background: rgba(255,255,255,0.2);
  color: #fff;
}
.hero-title {
  font-size: 28px;
  font-weight: 700;
  margin: 0 0 4px;
}
.hero-sub {
  font-size: 14px;
  color: rgba(255,255,255,0.6);
  margin: 0;
}

/* ── Body ── */
.trips-body {
  max-width: 800px;
  margin: 0 auto;
  padding: 24px 16px;
}

/* ── Card Grid ── */
.trips-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(360px, 1fr));
  gap: 16px;
}

.trip-card {
  background: var(--color-surface);
  border-radius: 14px;
  overflow: hidden;
  box-shadow: var(--shadow-sm);
  cursor: pointer;
  transition: var(--transition);
}
.trip-card:hover {
  box-shadow: var(--shadow-md);
  transform: translateY(-2px);
}

/* ── Card Header ── */
.card-header {
  background: linear-gradient(135deg, #0f172a, #1e3a5f);
  padding: 14px 18px;
}
.card-route {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 600;
  color: #fff;
}
.route-origin, .route-dest {
  display: flex;
  align-items: center;
  gap: 5px;
}
.point-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--color-primary);
  flex-shrink: 0;
}
.point-dot.dest {
  background: var(--color-secondary);
}
.route-arrow svg {
  flex-shrink: 0;
}

/* ── Card Body ── */
.card-body {
  padding: 14px 18px;
}
.card-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--color-text);
  margin: 0 0 8px;
}
.card-meta {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}
.meta-item {
  font-size: 12px;
  color: var(--color-text-secondary);
}

/* ── Card Footer ── */
.card-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 18px;
  border-top: 1px solid var(--color-border);
}
.status-badge {
  padding: 2px 10px;
  border-radius: 10px;
  font-size: 12px;
  font-weight: 500;
}
.status-badge.draft { background: rgba(255,255,255,0.15); color: #64748b; }
.status-badge.confirmed { background: rgba(34,197,94,0.1); color: #16a34a; }
.status-badge.ongoing { background: rgba(59,130,246,0.1); color: #2563eb; }
.status-badge.completed { background: rgba(168,85,247,0.1); color: #7c3aed; }
.card-time {
  font-size: 12px;
  color: var(--color-text-secondary);
}

/* ── Loading ── */
.loading-state {
  text-align: center;
  padding: 60px 20px;
  color: var(--color-text-secondary);
}
.loading-spinner {
  width: 36px;
  height: 36px;
  border: 3px solid var(--color-border);
  border-top-color: var(--color-primary);
  border-radius: 50%;
  margin: 0 auto 16px;
  animation: spin 0.8s linear infinite;
}
@keyframes spin {
  to { transform: rotate(360deg); }
}

/* ── Empty ── */
.empty-state {
  text-align: center;
  padding: 60px 20px;
}
.empty-icon {
  font-size: 48px;
  margin-bottom: 16px;
}
.empty-state h3 {
  font-size: 18px;
  color: var(--color-text);
  margin: 0 0 8px;
}
.empty-state p {
  font-size: 14px;
  color: var(--color-text-secondary);
  margin: 0 0 24px;
  max-width: 320px;
  margin-left: auto;
  margin-right: auto;
}
.empty-btn {
  padding: 10px 24px;
  border-radius: 10px;
  border: none;
  background: var(--color-primary);
  color: #fff;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: var(--transition);
}
.empty-btn:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(26, 115, 232, 0.3);
}

/* ── FAB ── */
.fab {
  position: fixed;
  bottom: 28px;
  right: 28px;
  width: 52px;
  height: 52px;
  border-radius: 50%;
  border: none;
  background: var(--color-accent);
  color: #fff;
  box-shadow: var(--shadow-warm);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: var(--transition);
  z-index: 100;
}
.fab:hover {
  transform: scale(1.08);
  box-shadow: 0 6px 20px rgba(255, 107, 53, 0.5);
}

/* ── Brand v0 ── */
.trips-page {
  background:
    radial-gradient(circle at 85% 5%, rgba(102, 139, 104, 0.10), transparent 28%),
    var(--color-bg);
}
.trips-hero {
  padding: 40px 28px 32px;
  background: transparent;
  color: var(--color-text);
}
.hero-bg {
  background: none;
}
.hero-content,
.trips-body {
  max-width: 1080px;
}
.back-btn {
  min-height: 38px;
  padding: 8px 13px;
  background: rgba(251, 250, 246, 0.72);
  border: 1px solid var(--color-border);
  border-radius: 12px;
  color: var(--color-text-secondary);
}
.back-btn:hover {
  background: var(--color-surface);
  color: var(--color-primary);
  border-color: rgba(35, 76, 90, 0.28);
}
.hero-title {
  margin-top: 20px;
  font-size: clamp(34px, 5vw, 52px);
  font-weight: 600;
  letter-spacing: -0.04em;
}
.hero-sub {
  margin-top: 8px;
  font-size: 15px;
  color: var(--color-text-secondary);
}
.trips-body {
  padding: 20px 28px 72px;
}
.trips-grid {
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 20px;
}
.trip-card {
  background: rgba(251, 250, 246, 0.92);
  border: 1px solid var(--color-border-subtle);
  border-radius: 20px;
  box-shadow: none;
}
.trip-card:hover {
  border-color: rgba(102, 139, 104, 0.42);
  box-shadow: var(--shadow-md);
  transform: translateY(-3px);
}
.card-header {
  padding: 18px 20px 12px;
  background: transparent;
}
.card-route {
  color: var(--color-primary);
}
.point-dot {
  background: var(--color-primary);
}
.point-dot.dest {
  background: var(--color-secondary);
}
.card-body {
  padding: 10px 20px 18px;
}
.card-title {
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 20px;
  font-weight: 600;
  line-height: 1.45;
}
.card-meta {
  gap: 8px 16px;
}
.meta-item {
  font-size: 13px;
}
.card-footer {
  padding: 13px 20px;
  border-top-color: var(--color-border-subtle);
}
.status-badge.confirmed,
.status-badge.completed {
  background: var(--color-secondary-ghost);
  color: #4f7653;
}
.empty-state {
  max-width: 520px;
  margin: 24px auto;
  padding: 52px 32px;
  background: rgba(251, 250, 246, 0.72);
  border: 1px solid var(--color-border-subtle);
  border-radius: 24px;
}
.empty-icon {
  display: block;
  width: 80px;
  height: 80px;
  object-fit: cover;
  margin: 0 auto 20px;
  border-radius: 20px;
}
.empty-btn {
  min-height: 42px;
  background: var(--color-primary);
  border-radius: 12px;
}
.empty-btn:hover {
  background: var(--color-primary-light);
  box-shadow: none;
}
.fab {
  width: 56px;
  height: 56px;
  background: var(--color-primary);
  box-shadow: 0 10px 28px rgba(35, 76, 90, 0.22);
}
.fab:hover {
  background: var(--color-primary-light);
  transform: translateY(-2px);
  box-shadow: 0 14px 32px rgba(35, 76, 90, 0.24);
}
</style>
