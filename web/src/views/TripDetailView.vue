<template>
  <div class="trip-page">
    <!-- ── Premium Hero Roadbook Header ── -->
    <header class="trip-hero" v-if="trip">
      <div class="hero-bg">
        <div class="hero-grain"></div>
        <div class="hero-glow glow-1"></div>
        <div class="hero-glow glow-2"></div>
      </div>
      <div class="hero-content">
        <div class="hero-top-row">
          <button class="nav-pill" @click="$router.back()">
            <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
              <path d="M19 12H5M12 19l-7-7 7-7"/>
            </svg>
            返回
          </button>
          <button class="nav-pill" @click="$router.push('/trips')">
            <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
              <rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/>
            </svg>
            我的行程
          </button>
        </div>

        <!-- Route dossier identity -->
        <div class="hero-route-ribbon">
          <div class="route-origin">
            <span class="route-marker origin-marker"></span>
            <span class="route-label">{{ trip.origin_name }}</span>
          </div>
          <div class="route-connector">
            <svg class="route-arc" viewBox="0 0 200 24" preserveAspectRatio="none">
              <path d="M0 12 Q50 0 100 12 Q150 24 200 12" fill="none" stroke="rgba(255,255,255,0.25)" stroke-width="1.5" stroke-dasharray="6 4"/>
            </svg>
            <span class="route-km" v-if="trip.total_distance_km">{{ trip.total_distance_km }} km</span>
          </div>
          <div class="route-destination">
            <span class="route-marker dest-marker"></span>
            <span class="route-label">{{ trip.destination_name }}</span>
          </div>
        </div>

        <h1 class="hero-title">{{ trip.title }}</h1>

        <div class="hero-dossier-meta">
          <div class="meta-chip" v-if="trip.start_date">
            <svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round">
              <rect x="2" y="3" width="12" height="11" rx="1.5"/><path d="M2 7h12M5 1v3M11 1v3"/>
            </svg>
            <span>{{ trip.start_date }} — {{ trip.end_date }}</span>
          </div>
          <span class="status-pill" :class="trip.status">{{ statusLabel(trip.status) }}</span>
        </div>

        <div class="hero-actions">
          <button class="action-btn primary" @click="$router.push(`/trip/${trip.id}/roadbook`)">
            <svg viewBox="0 0 20 20" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round">
              <path d="M4 2h12a1 1 0 011 1v14l-3.5-2L6 17V3a1 1 0 011-1z"/>
            </svg>
            查看路书
          </button>
          <button class="action-btn ghost" @click="showEditDialog = true">
            <svg viewBox="0 0 20 20" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round">
              <path d="M12 3l5 5L7 18H2v-5L12 3z"/>
            </svg>
            编辑
          </button>
          <button class="action-btn ghost" @click="continuePlanning">
            <svg viewBox="0 0 20 20" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round">
              <path d="M4 10a6 6 0 0111.3-2.8M18 2v5h-5"/><path d="M16 10a6 6 0 01-11.3 2.8M2 18v-5h5"/>
            </svg>
            继续优化
          </button>
          <button class="action-btn ghost danger" @click="confirmDelete">
            <svg viewBox="0 0 20 20" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round">
              <path d="M5 5l10 10M15 5L5 15"/>
            </svg>
            删除
          </button>
        </div>
      </div>
    </header>

    <!-- ── Route Overview Map ── -->
    <div class="map-section" v-if="trip">
      <div class="map-section-inner">
        <div class="section-header">
          <div class="section-header-bar"></div>
          <h2 class="section-title">行程全览</h2>
          <span class="section-subtitle" v-if="trip.days">共 {{ trip.days.length }} 天</span>
        </div>
        <TripMap
          ref="tripMapRef"
          :segments="flatSegments"
          :pois="flatPois"
          :segment-route-entries="segmentRouteEntries"
          :origin-lat="trip.origin_lat"
          :origin-lng="trip.origin_lng"
          :destination-lat="trip.destination_lat"
          :destination-lng="trip.destination_lng"
          :origin-name="trip.origin_name"
          :destination-name="trip.destination_name"
          @segment-click="onMapSegmentClick"
        />
      </div>
    </div>

    <!-- ── Roadbook Timeline ── -->
    <div class="trip-body" v-if="trip">
      <div class="roadbook-header">
        <div class="section-header">
          <div class="section-header-bar"></div>
          <h2 class="section-title">每日路书</h2>
        </div>
      </div>

      <div class="journey-timeline">
        <div
          v-for="(day, idx) in trip.days"
          :key="day.id"
          class="day-card slide-up"
          :style="{ animationDelay: `${idx * 0.08}s` }"
        >
          <!-- Day marker column -->
          <div class="day-marker">
            <div class="day-badge" :style="dayBadgeStyle(day.day_index)">D{{ day.day_index }}</div>
            <div class="day-spine" v-if="idx < trip.days.length - 1"></div>
          </div>

          <!-- Day content card -->
          <div class="day-content" :style="{ '--day-accent': dayColor(day.day_index) }">
            <div class="day-header">
              <div class="day-title-group">
                <h3 class="day-title">
                  <span v-if="day.stay_city">{{ day.stay_city }}</span>
                  <span v-else>Day {{ day.day_index }}</span>
                </h3>
                <div class="day-stats">
                  <span class="stat" v-if="day.total_distance_km">
                    <svg viewBox="0 0 16 16" width="12" height="12" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round">
                      <path d="M1 8h14M11 4l4 4-4 4"/>
                    </svg>
                    {{ day.total_distance_km }} km
                  </span>
                  <span class="stat" v-if="day.total_duration_hours">
                    <svg viewBox="0 0 16 16" width="12" height="12" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round">
                      <circle cx="8" cy="8" r="6"/><path d="M8 5v3l2 2"/>
                    </svg>
                    {{ day.total_duration_hours }}h
                  </span>
                </div>
              </div>
            </div>
            <p v-if="day.summary" class="day-summary">{{ day.summary }}</p>

            <!-- Segments -->
            <div class="segments">
              <div v-for="seg in day.segments" :key="seg.id" class="segment-item"
                   :data-segment-id="seg.id"
                   :class="{ 'segment-highlighted': highlightedSegmentId === seg.id }"
                   @click="onTimelineSegmentClick(seg.id)"
              >
                <div class="seg-rail">
                  <div class="seg-node seg-node-start"></div>
                  <div class="seg-rail-line"></div>
                  <div class="seg-node seg-node-end"></div>
                </div>
                <div class="seg-detail">
                  <div class="seg-route">
                    <span class="seg-point-name">{{ seg.origin_name }}</span>
                    <svg class="seg-arrow" viewBox="0 0 24 8" width="28" height="8" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round">
                      <path d="M0 4h20M16 1l4 3-4 3"/>
                    </svg>
                    <span class="seg-point-name">{{ seg.destination_name }}</span>
                  </div>
                  <div class="seg-meta">
                    <span v-if="seg.distance_km">{{ seg.distance_km }} km</span>
                    <span class="meta-sep" v-if="seg.distance_km && seg.duration_minutes">·</span>
                    <span v-if="seg.duration_minutes">{{ seg.duration_minutes }} 分钟</span>
                  </div>
                  <p v-if="seg.notes" class="seg-notes">{{ seg.notes }}</p>

                  <!-- POI Recommendations -->
                  <div v-if="seg.poi_recommendations && seg.poi_recommendations.length" class="seg-pois">
                    <div class="pois-header">
                      <svg viewBox="0 0 16 16" width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round">
                        <path d="M8 1l2.1 4.3 4.7.7-3.4 3.3.8 4.7L8 11.8 3.8 14l.8-4.7L1.2 6l4.7-.7z"/>
                      </svg>
                      <span>沿途推荐</span>
                    </div>
                    <div class="poi-grid">
                      <div v-for="poi in seg.poi_recommendations" :key="poi.id" class="poi-card"
                           :class="{ 'poi-card--expanded': expandedPoiId === poi.id }"
                      >
                        <div class="poi-card-header">
                          <span class="poi-name">{{ poi.name }}</span>
                          <div class="poi-header-actions">
                            <span class="poi-badge" :data-type="poi.type">{{ poiTypeLabel(poi.type) }}</span>
                            <button class="poi-evidence-toggle"
                                    :class="{ 'is-active': expandedPoiId === poi.id }"
                                    :disabled="evidenceLoading.has(poi.id)"
                                    @click.stop="toggleEvidence(poi.id)"
                                    title="查看推荐依据"
                            >
                              <svg v-if="!evidenceLoading.has(poi.id)" viewBox="0 0 16 16" width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round">
                                <path d="M2 5l6 6 6-6"/>
                              </svg>
                              <span v-else class="poi-evidence-spinner"></span>
                            </button>
                          </div>
                        </div>
                        <span v-if="poi.rating" class="poi-rating">
                          <span class="rating-stars" :style="{ '--rating': poi.rating }"></span>
                          <span class="rating-num">{{ poi.rating }}</span>
                        </span>

                        <!-- Evidence panel (lazy-loaded) -->
                        <div v-if="expandedPoiId === poi.id" class="poi-evidence-panel" @click.stop>
                          <div v-if="evidenceLoading.has(poi.id)" class="evidence-loading">
                            <span class="evidence-loading-dot"></span>
                            加载中...
                          </div>
                          <div v-else-if="evidenceMap.get(poi.id)?.length" class="evidence-list">
                            <div v-for="ev in evidenceMap.get(poi.id)" :key="ev.id" class="evidence-item">
                              <div class="evidence-item-title">{{ ev.title }}</div>
                              <div v-if="ev.source_name" class="evidence-item-source">
                                <svg viewBox="0 0 16 16" width="11" height="11" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round">
                                  <path d="M6 2h7a1 1 0 011 1v7M2 10h7a1 1 0 011 1v3H3a1 1 0 01-1-1v-3z"/><path d="M10 2v3h3"/>
                                </svg>
                                {{ ev.source_name }}
                              </div>
                              <p v-if="ev.summary" class="evidence-item-summary">{{ ev.summary }}</p>
                              <a v-if="ev.source_url" :href="ev.source_url" target="_blank" rel="noopener" class="evidence-item-link" @click.stop>
                                查看来源
                                <svg viewBox="0 0 16 16" width="10" height="10" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round">
                                  <path d="M5 3h8v8M13 3L5 11"/>
                                </svg>
                              </a>
                            </div>
                          </div>
                          <div v-else class="evidence-empty">暂无推荐依据</div>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div v-else class="loading-state">
      <div class="loading-spinner"></div>
      <p>正在加载行程...</p>
    </div>

    <!-- Edit dialog -->
    <div v-if="showEditDialog" class="dialog-overlay" @click.self="showEditDialog = false">
      <div class="dialog-box">
        <h3 class="dialog-title">编辑行程</h3>
        <div class="dialog-body">
          <label class="field-label">行程标题</label>
          <input v-model="editForm.title" class="field-input" type="text" placeholder="输入行程标题" />

          <label class="field-label">出发日期</label>
          <input v-model="editForm.start_date" class="field-input" type="date" />

          <label class="field-label">返回日期</label>
          <input v-model="editForm.end_date" class="field-input" type="date" />

          <label class="field-label">预算（元）</label>
          <input v-model="editForm.budget" class="field-input" type="number" placeholder="选填" />

          <label class="field-label">状态</label>
          <select v-model="editForm.status" class="field-input">
            <option value="draft">草稿</option>
            <option value="confirmed">已确认</option>
            <option value="ongoing">进行中</option>
            <option value="completed">已完成</option>
          </select>
        </div>
        <div class="dialog-actions">
          <button class="dialog-btn cancel" @click="showEditDialog = false">取消</button>
          <button class="dialog-btn confirm" @click="saveEdit" :disabled="saving">{{ saving ? '保存中...' : '保存' }}</button>
        </div>
      </div>
    </div>

    <!-- Delete confirm dialog -->
    <div v-if="showDeleteConfirm" class="dialog-overlay" @click.self="showDeleteConfirm = false">
      <div class="dialog-box">
        <h3 class="dialog-title">确认删除</h3>
        <p class="dialog-msg">确定要删除行程「{{ trip?.title }}」吗？此操作不可恢复。</p>
        <div class="dialog-actions">
          <button class="dialog-btn cancel" @click="showDeleteConfirm = false">取消</button>
          <button class="dialog-btn danger-btn" @click="doDelete" :disabled="deleting">{{ deleting ? '删除中...' : '确认删除' }}</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { tripApi, chatApi, evidenceApi } from '@/api'
import type { TripDetail, TripSegment as TripSegmentType, POI, SegmentRouteEntry, EvidenceItem } from '@/types'
import TripMap from '@/components/TripMap.vue'

const route = useRoute()
const router = useRouter()
const trip = ref<TripDetail | null>(null)

// 地图数据
const flatSegments = computed<TripSegmentType[]>(() => {
  if (!trip.value?.days) return []
  return trip.value.days
    .slice()
    .sort((a, b) => a.day_index - b.day_index)
    .flatMap(d => (d.segments || []).slice().sort((a, b) => a.segment_index - b.segment_index))
})

const flatPois = computed<POI[]>(() => {
  return flatSegments.value.flatMap(s => s.poi_recommendations || [])
})

// Per-segment route metadata for map ↔ timeline sync
const segmentRouteEntries = computed<SegmentRouteEntry[]>(() => {
  if (!trip.value?.days) return []
  return trip.value.days
    .slice()
    .sort((a, b) => a.day_index - b.day_index)
    .flatMap(d =>
      (d.segments || [])
        .slice()
        .sort((a, b) => a.segment_index - b.segment_index)
        .map(seg => ({
          id: seg.id,
          day_index: d.day_index,
          segment_index: seg.segment_index,
          stay_city: d.stay_city,
          summary: d.summary,
          segment: seg,
        })),
    )
})

// Map ↔ Timeline sync state
const tripMapRef = ref<InstanceType<typeof TripMap> | null>(null)
const highlightedSegmentId = ref<string | null>(null)

// ── POI Evidence state ──
const evidenceMap = reactive<Map<string, EvidenceItem[]>>(new Map())
const evidenceLoading = reactive<Set<string>>(new Set())
const expandedPoiId = ref<string | null>(null)

async function toggleEvidence(poiId: string) {
  if (expandedPoiId.value === poiId) {
    expandedPoiId.value = null
    return
  }
  expandedPoiId.value = poiId
  // Lazy-load if not already fetched
  if (!evidenceMap.has(poiId) && !evidenceLoading.has(poiId)) {
    evidenceLoading.add(poiId)
    try {
      const { data } = await evidenceApi.getByPoi(poiId)
      evidenceMap.set(poiId, data)
    } catch (e) {
      console.error('Failed to load evidence for POI:', poiId, e)
      evidenceMap.set(poiId, [])
    } finally {
      evidenceLoading.delete(poiId)
    }
  }
}

const DAY_COLORS = [
  '#234c5a',
  '#668b68',
  '#d97745',
  '#647c77',
  '#8a6f62',
]

function dayColor(dayIndex: number): string {
  const normalized = Math.max(0, dayIndex - 1)
  return DAY_COLORS[normalized % DAY_COLORS.length]
}

function hexToRgba(hex: string, alpha: number): string {
  const normalized = hex.replace('#', '')
  const full = normalized.length === 3
    ? normalized.split('').map(ch => ch + ch).join('')
    : normalized

  const value = Number.parseInt(full, 16)
  const r = (value >> 16) & 255
  const g = (value >> 8) & 255
  const b = value & 255
  return `rgba(${r}, ${g}, ${b}, ${alpha})`
}

function dayBadgeStyle(dayIndex: number) {
  const color = dayColor(dayIndex)
  return {
    background: color,
    boxShadow: `0 2px 10px ${hexToRgba(color, 0.35)}`,
  }
}

function onTimelineSegmentClick(segId: string) {
  highlightedSegmentId.value = segId
  const map = tripMapRef.value as any
  map?.highlightSegment?.(segId)
}

function onMapSegmentClick(segId: string) {
  highlightedSegmentId.value = segId
  const el = document.querySelector(`[data-segment-id="${segId}"]`)
  if (el) {
    const targetTop = el.getBoundingClientRect().top + window.scrollY - (window.innerHeight - el.clientHeight) / 2
    window.scrollTo({ top: Math.max(0, targetTop), behavior: 'smooth' })
  }
}

// 编辑弹窗
const showEditDialog = ref(false)
const saving = ref(false)
const editForm = reactive({
  title: '',
  start_date: '',
  end_date: '',
  budget: '',
  status: 'draft',
})

// 删除确认
const showDeleteConfirm = ref(false)
const deleting = ref(false)

onMounted(async () => {
  await loadTrip()
})

async function loadTrip() {
  try {
    const { data } = await tripApi.get(route.params.id as string)
    trip.value = data
    // 初始化编辑表单
    editForm.title = data.title || ''
    editForm.start_date = data.start_date || ''
    editForm.end_date = data.end_date || ''
    editForm.budget = data.budget ? String(data.budget) : ''
    editForm.status = data.status || 'draft'
  } catch (e) {
    console.error('Failed to load trip:', e)
  }
}

function statusLabel(status: string) {
  const map: Record<string, string> = { draft: '草稿', confirmed: '已确认', ongoing: '进行中', completed: '已完成' }
  return map[status] || status
}

function poiTypeLabel(type: string) {
  const map: Record<string, string> = {
    scenic: '景点', restaurant: '餐饮', gas_station: '加油站',
    charging: '充电桩', service_area: '服务区', hotel: '住宿',
    parking: '停车场', toilet: '卫生间', other: '其他',
  }
  return map[type] || type
}

async function saveEdit() {
  if (!trip.value) return
  saving.value = true
  try {
    const payload: Record<string, unknown> = {
      title: editForm.title,
      status: editForm.status,
    }
    if (editForm.start_date) payload.start_date = editForm.start_date
    if (editForm.end_date) payload.end_date = editForm.end_date
    if (editForm.budget) payload.budget = Number(editForm.budget)
    await tripApi.update(trip.value.id, payload)
    showEditDialog.value = false
    await loadTrip()
  } catch (e) {
    console.error('Failed to save edit:', e)
  } finally {
    saving.value = false
  }
}

function confirmDelete() {
  showDeleteConfirm.value = true
}

async function doDelete() {
  if (!trip.value) return
  deleting.value = true
  try {
    await tripApi.delete(trip.value.id)
    router.push('/trips')
  } catch (e) {
    console.error('Failed to delete trip:', e)
  } finally {
    deleting.value = false
  }
}

async function continuePlanning() {
  if (!trip.value) return
  try {
    const { data } = await chatApi.createSession({ trip_id: trip.value.id })
    router.push({ path: '/', query: { session: data.id } })
  } catch (e) {
    console.error('Failed to create session:', e)
    // fallback: just go to chat
    router.push('/')
  }
}
</script>

<style scoped>
/* ═══════════════════════════════════════════
   TRIP DETAIL — Digital Roadbook
   Aesthetic: Luxury travel dossier / editorial
   ═══════════════════════════════════════════ */

.trip-page {
  min-height: 100vh;
  background: var(--color-bg);
}

/* ── Hero Section ────────────────────────── */
.trip-hero {
  position: relative;
  padding: var(--space-xl) var(--space-lg) var(--space-2xl);
  background: linear-gradient(160deg, #0b1d32 0%, #14304d 35%, #1a3f5c 60%, #163329 100%);
  color: #fff;
  overflow: hidden;
}

.hero-bg {
  position: absolute;
  inset: 0;
  pointer-events: none;
}

.hero-grain {
  position: absolute;
  inset: 0;
  opacity: 0.03;
  background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
  background-size: 200px 200px;
}

.hero-glow {
  position: absolute;
  border-radius: 50%;
  filter: blur(80px);
}
.glow-1 {
  width: 400px;
  height: 400px;
  top: -100px;
  left: -80px;
  background: rgba(232, 116, 42, 0.08);
}
.glow-2 {
  width: 300px;
  height: 300px;
  bottom: -80px;
  right: -60px;
  background: rgba(58, 123, 213, 0.08);
}

.hero-content {
  position: relative;
  max-width: 820px;
  margin: 0 auto;
}

.hero-top-row {
  display: flex;
  justify-content: space-between;
  margin-bottom: var(--space-xl);
}

.nav-pill {
  display: inline-flex;
  align-items: center;
  gap: var(--space-xs);
  background: rgba(255, 255, 255, 0.07);
  border: 1px solid rgba(255, 255, 255, 0.08);
  color: rgba(255, 255, 255, 0.65);
  padding: 5px 14px;
  border-radius: 20px;
  font-size: var(--text-sm);
  cursor: pointer;
  transition: var(--transition);
  backdrop-filter: blur(8px);
}
.nav-pill:hover {
  background: rgba(255, 255, 255, 0.14);
  color: rgba(255, 255, 255, 0.9);
  border-color: rgba(255, 255, 255, 0.15);
}

/* ── Route Ribbon ── */
.hero-route-ribbon {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  margin-bottom: var(--space-md);
}

.route-origin,
.route-destination {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  flex-shrink: 0;
}

.route-marker {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}
.origin-marker {
  background: #7eb6ff;
  box-shadow: 0 0 8px rgba(126, 182, 255, 0.5);
}
.dest-marker {
  background: var(--color-accent-light, #f59e4b);
  box-shadow: 0 0 8px rgba(245, 158, 75, 0.5);
}

.route-label {
  font-size: var(--text-lg);
  font-weight: 600;
  letter-spacing: 0.02em;
  color: rgba(255, 255, 255, 0.92);
}

.route-connector {
  flex: 1;
  min-width: 40px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  position: relative;
}
.route-arc {
  width: 100%;
  height: 16px;
}
.route-km {
  font-size: var(--text-xs);
  color: rgba(255, 255, 255, 0.45);
  letter-spacing: 0.08em;
  font-weight: 500;
  font-variant-numeric: tabular-nums;
}

/* ── Title ── */
.hero-title {
  font-size: var(--text-3xl);
  font-weight: 800;
  letter-spacing: -0.01em;
  margin: var(--space-sm) 0 var(--space-md);
  line-height: var(--leading-tight);
  color: #fff;
}

/* ── Dossier Meta ── */
.hero-dossier-meta {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  margin-bottom: var(--space-lg);
}

.meta-chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 12px;
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.07);
  border-radius: 20px;
  font-size: var(--text-sm);
  color: rgba(255, 255, 255, 0.6);
  backdrop-filter: blur(4px);
}

.status-pill {
  padding: 4px 12px;
  border-radius: 20px;
  font-size: var(--text-xs);
  font-weight: 600;
  letter-spacing: 0.03em;
  text-transform: uppercase;
}
.status-pill.draft     { background: rgba(255,255,255,0.08); color: rgba(255,255,255,0.55); }
.status-pill.confirmed { background: rgba(34,197,94,0.15); color: #86efac; }
.status-pill.ongoing   { background: rgba(59,130,246,0.15); color: #93c5fd; }
.status-pill.completed { background: rgba(168,85,247,0.15); color: #c4b5fd; }

/* ── Actions ── */
.hero-actions {
  display: flex;
  gap: var(--space-sm);
  flex-wrap: wrap;
}

.action-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 9px 20px;
  border-radius: var(--radius-lg);
  border: none;
  font-size: var(--text-body);
  font-weight: 500;
  cursor: pointer;
  transition: var(--transition);
}
.action-btn.primary {
  background: linear-gradient(135deg, var(--color-primary) 0%, var(--color-primary-light) 100%);
  color: #fff;
  box-shadow: 0 4px 16px rgba(21, 83, 168, 0.35);
}
.action-btn.primary:hover {
  transform: translateY(-1px);
  box-shadow: 0 6px 20px rgba(21, 83, 168, 0.45);
}
.action-btn.ghost {
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.1);
  color: rgba(255, 255, 255, 0.75);
}
.action-btn.ghost:hover {
  background: rgba(255, 255, 255, 0.12);
  color: #fff;
  border-color: rgba(255, 255, 255, 0.18);
}
.action-btn.ghost.danger {
  color: rgba(252, 165, 165, 0.7);
  border-color: rgba(239, 68, 68, 0.15);
}
.action-btn.ghost.danger:hover {
  background: rgba(239, 68, 68, 0.12);
  color: #fca5a5;
  border-color: rgba(239, 68, 68, 0.25);
}

/* ── Map Section ────────────────────────── */
.map-section {
  max-width: 820px;
  margin: 0 auto;
  padding: var(--space-xl) var(--space-lg) 0;
}

.map-section-inner {
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-md);
  overflow: hidden;
  border: 1px solid var(--color-border-subtle);
}

.section-header {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  padding: var(--space-md) var(--space-lg);
  border-bottom: 1px solid var(--color-border-subtle);
}

.section-header-bar {
  width: 3px;
  height: 18px;
  border-radius: 2px;
  background: linear-gradient(180deg, var(--color-primary), var(--color-accent));
  flex-shrink: 0;
}

.section-title {
  font-size: var(--text-base);
  font-weight: 700;
  color: var(--color-text);
  margin: 0;
  letter-spacing: 0.01em;
}

.section-subtitle {
  font-size: var(--text-sm);
  color: var(--color-text-muted);
  margin-left: auto;
}

/* ── Roadbook Timeline ──────────────────── */
.trip-body {
  max-width: 820px;
  margin: 0 auto;
  padding: var(--space-lg) var(--space-lg) var(--space-2xl);
}

.roadbook-header {
  margin-bottom: var(--space-lg);
}

.journey-timeline {
  position: relative;
}

.day-card {
  display: flex;
  gap: var(--space-lg);
  margin-bottom: var(--space-xs);
}

/* Day marker */
.day-marker {
  display: flex;
  flex-direction: column;
  align-items: center;
  flex-shrink: 0;
  width: 44px;
  padding-top: 4px;
}

.day-badge {
  width: 40px;
  height: 40px;
  border-radius: var(--radius-sm);
  color: #fff;
  font-size: var(--text-sm);
  font-weight: 800;
  letter-spacing: 0.02em;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.day-spine {
  width: 2px;
  flex: 1;
  min-height: 16px;
  margin-top: 6px;
  background: linear-gradient(180deg, var(--color-border) 0%, transparent 100%);
}

/* Day content */
.day-content {
  flex: 1;
  background: var(--color-surface);
  border-radius: var(--radius-md);
  padding: var(--space-lg);
  box-shadow: var(--shadow-sm);
  border-left: 3px solid var(--day-accent, var(--color-primary));
  margin-bottom: var(--space-lg);
  transition: box-shadow 0.25s ease;
}
.day-content:hover {
  box-shadow: var(--shadow-md);
}

.day-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: var(--space-sm);
}

.day-title-group {
  flex: 1;
}

.day-title {
  font-size: var(--text-lg);
  font-weight: 700;
  color: var(--color-text);
  margin: 0 0 4px;
  letter-spacing: -0.01em;
}

.day-stats {
  display: flex;
  gap: var(--space-md);
}

.stat {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: var(--text-sm);
  color: var(--color-text-muted);
  font-variant-numeric: tabular-nums;
}
.stat svg {
  opacity: 0.5;
}

.day-summary {
  font-size: var(--text-body);
  color: var(--color-text-secondary);
  margin: 0 0 var(--space-md);
  line-height: var(--leading-normal);
}

/* ── Segments ── */
.segments {
  border-top: 1px solid var(--color-border-subtle);
  padding-top: var(--space-sm);
}

.segment-item {
  display: flex;
  gap: var(--space-md);
  padding: var(--space-sm) var(--space-xs);
  padding-left: var(--space-sm);
  margin-top: var(--space-xs);
  cursor: pointer;
  border-radius: var(--radius-sm);
  transition: background 0.2s ease, box-shadow 0.2s ease;
}
.segment-item:hover {
  background: var(--color-primary-subtle);
}

.segment-highlighted {
  background: var(--color-primary-ghost);
  box-shadow: inset 3px 0 0 var(--color-primary);
}

/* Segment rail */
.seg-rail {
  display: flex;
  flex-direction: column;
  align-items: center;
  width: 14px;
  flex-shrink: 0;
  padding-top: 5px;
}

.seg-node {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
  border: 2px solid;
}
.seg-node-start {
  border-color: var(--color-primary);
  background: var(--color-surface);
}
.seg-node-end {
  border-color: var(--color-accent);
  background: var(--color-surface);
}

.seg-rail-line {
  width: 2px;
  flex: 1;
  min-height: 10px;
  background: var(--color-border-subtle);
}

/* Segment detail */
.seg-detail {
  flex: 1;
  min-width: 0;
}

.seg-route {
  display: flex;
  align-items: center;
  gap: var(--space-xs);
  flex-wrap: wrap;
}

.seg-point-name {
  font-size: var(--text-body);
  font-weight: 600;
  color: var(--color-text);
}

.seg-arrow {
  color: var(--color-text-muted);
  opacity: 0.4;
  flex-shrink: 0;
}

.seg-meta {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: var(--text-sm);
  color: var(--color-text-muted);
  margin-top: 3px;
  font-variant-numeric: tabular-nums;
}

.meta-sep {
  opacity: 0.3;
}

.seg-notes {
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
  margin: 6px 0 0;
  line-height: var(--leading-normal);
  padding-left: 0;
}

/* ── POI Recommendations ── */
.seg-pois {
  margin-top: var(--space-md);
  padding-top: var(--space-md);
  border-top: 1px dashed var(--color-border);
}

.pois-header {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--color-text-secondary);
  margin-bottom: var(--space-sm);
}
.pois-header svg {
  color: var(--color-accent);
  opacity: 0.7;
}

.poi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
  gap: var(--space-sm);
}

.poi-card {
  padding: var(--space-sm) var(--space-md);
  border-radius: var(--radius-sm);
  background: var(--color-bg);
  border: 1px solid var(--color-border-subtle);
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
}
.poi-card:hover {
  border-color: var(--color-border);
  box-shadow: var(--shadow-sm);
}

.poi-card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-xs);
  margin-bottom: 3px;
}

.poi-name {
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--color-text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.poi-badge {
  font-size: var(--text-xs);
  padding: 1px 7px;
  border-radius: 10px;
  font-weight: 500;
  white-space: nowrap;
  flex-shrink: 0;
}
.poi-badge[data-type="scenic"]      { background: #eff6ff; color: #2563eb; }
.poi-badge[data-type="restaurant"]  { background: #fff7ed; color: #c2410c; }
.poi-badge[data-type="gas_station"] { background: #f0fdf4; color: #16a34a; }
.poi-badge[data-type="charging"]    { background: #f0fdf4; color: #15803d; }
.poi-badge[data-type="service_area"]{ background: #f8fafc; color: #475569; }
.poi-badge[data-type="hotel"]       { background: #faf5ff; color: #7c3aed; }
.poi-badge[data-type="parking"]     { background: #f8fafc; color: #64748b; }
.poi-badge[data-type="toilet"]      { background: #f8fafc; color: #64748b; }

.poi-rating {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  font-size: var(--text-xs);
  color: var(--color-accent);
  font-weight: 500;
}
.rating-num {
  font-variant-numeric: tabular-nums;
}

/* ── POI Evidence ── */
.poi-card--expanded {
  grid-column: 1 / -1;
}

.poi-header-actions {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
}

.poi-evidence-toggle {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  border: none;
  background: transparent;
  color: var(--color-text-muted);
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: background 0.2s ease, color 0.2s ease, transform 0.25s ease;
  padding: 0;
}
.poi-evidence-toggle:hover {
  background: var(--color-primary-ghost);
  color: var(--color-primary);
}
.poi-evidence-toggle.is-active {
  transform: rotate(180deg);
  color: var(--color-primary);
}
.poi-evidence-toggle:disabled {
  cursor: wait;
}

.poi-evidence-spinner {
  width: 12px;
  height: 12px;
  border: 2px solid var(--color-border);
  border-top-color: var(--color-primary);
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}

.poi-evidence-panel {
  margin-top: var(--space-sm);
  padding-top: var(--space-sm);
  border-top: 1px dashed var(--color-border-subtle);
}

.evidence-loading {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  padding: var(--space-xs) 0;
}

.evidence-loading-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--color-primary);
  animation: evidence-pulse 1s ease-in-out infinite;
}
@keyframes evidence-pulse {
  0%, 100% { opacity: 0.3; transform: scale(0.8); }
  50% { opacity: 1; transform: scale(1); }
}

.evidence-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-xs);
}

.evidence-item {
  padding: var(--space-xs) var(--space-sm);
  border-radius: calc(var(--radius-sm) - 2px);
  background: var(--color-surface);
  border: 1px solid var(--color-border-subtle);
  transition: border-color 0.2s ease;
}
.evidence-item:hover {
  border-color: var(--color-border);
}

.evidence-item-title {
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--color-text);
  line-height: 1.4;
}

.evidence-item-source {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  margin-top: 2px;
}

.evidence-item-summary {
  font-size: var(--text-xs);
  color: var(--color-text-secondary);
  margin: 3px 0 0;
  line-height: var(--leading-normal);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.evidence-item-link {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  font-size: var(--text-xs);
  font-weight: 500;
  color: var(--color-primary);
  text-decoration: none;
  margin-top: 4px;
  transition: opacity 0.2s ease;
}
.evidence-item-link:hover {
  opacity: 0.75;
}

.evidence-empty {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  padding: var(--space-xs) 0;
  font-style: italic;
}

/* ── Loading State ── */
.loading-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 60vh;
  color: var(--color-text-secondary);
}

.loading-spinner {
  width: 32px;
  height: 32px;
  border: 3px solid var(--color-border);
  border-top-color: var(--color-primary);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  margin-bottom: var(--space-md);
}
@keyframes spin {
  to { transform: rotate(360deg); }
}

/* ── Dialog ── */
.dialog-overlay {
  position: fixed;
  inset: 0;
  background: rgba(12, 26, 46, 0.45);
  backdrop-filter: blur(6px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 200;
}

.dialog-box {
  background: var(--color-surface);
  border-radius: var(--radius-xl);
  padding: var(--space-xl);
  width: 420px;
  max-width: 90vw;
  box-shadow: var(--shadow-lg);
}

.dialog-title {
  font-size: var(--text-xl);
  font-weight: 700;
  color: var(--color-text);
  margin: 0 0 var(--space-lg);
}

.dialog-body {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
}

.dialog-msg {
  font-size: var(--text-body);
  color: var(--color-text-secondary);
  line-height: var(--leading-normal);
  margin: 0;
}

.field-label {
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--color-text-secondary);
  margin-bottom: 2px;
}

.field-input {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  font-size: var(--text-body);
  color: var(--color-text);
  background: var(--color-bg);
  outline: none;
  transition: var(--transition);
  box-sizing: border-box;
}
.field-input:focus {
  border-color: var(--color-primary);
  box-shadow: 0 0 0 3px var(--color-primary-ghost);
}

.dialog-actions {
  display: flex;
  justify-content: flex-end;
  gap: var(--space-sm);
  margin-top: var(--space-lg);
}

.dialog-btn {
  padding: 10px 20px;
  border-radius: var(--radius-sm);
  border: none;
  font-size: var(--text-body);
  font-weight: 500;
  cursor: pointer;
  transition: var(--transition);
}
.dialog-btn.cancel {
  background: var(--color-bg);
  color: var(--color-text-secondary);
}
.dialog-btn.cancel:hover {
  background: var(--color-border);
}
.dialog-btn.confirm {
  background: linear-gradient(135deg, var(--color-primary), var(--color-primary-light));
  color: #fff;
}
.dialog-btn.confirm:hover {
  box-shadow: 0 4px 12px rgba(21, 83, 168, 0.3);
}
.dialog-btn.danger-btn {
  background: #ef4444;
  color: #fff;
}
.dialog-btn.danger-btn:hover {
  background: #dc2626;
}
.dialog-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

/* ── Responsive ── */
@media (max-width: 640px) {
  .trip-hero {
    padding: var(--space-lg) var(--space-md) var(--space-xl);
  }
  .hero-title {
    font-size: var(--text-2xl);
  }
  .route-label {
    font-size: var(--text-body);
  }
  .hero-actions {
    flex-direction: column;
  }
  .action-btn {
    justify-content: center;
  }
  .map-section {
    padding: var(--space-md) var(--space-sm) 0;
  }
  .section-header {
    padding: var(--space-sm) var(--space-md);
  }
  .trip-body {
    padding: var(--space-md) var(--space-sm) var(--space-xl);
  }
  .day-card {
    gap: var(--space-sm);
  }
  .day-marker {
    width: 36px;
  }
  .day-badge {
    width: 34px;
    height: 34px;
    font-size: var(--text-xs);
  }
  .day-content {
    padding: var(--space-md);
  }
  .seg-route {
    flex-direction: column;
    align-items: flex-start;
    gap: 2px;
  }
  .seg-arrow {
    transform: rotate(90deg);
  }
  .poi-grid {
    grid-template-columns: 1fr;
  }
}

/* ── Brand v0: calm roadbook editorial ── */
.trip-hero {
  padding: 36px 28px 54px;
  background: #234c5a;
}
.hero-grain,
.hero-glow {
  display: none;
}
.hero-content,
.map-section-inner,
.trip-body {
  max-width: 1080px;
}
.hero-top-row {
  margin-bottom: 44px;
}
.nav-pill {
  min-height: 38px;
  padding: 8px 14px;
  background: rgba(255, 255, 255, 0.08);
  border-color: rgba(255, 255, 255, 0.13);
  border-radius: 12px;
  color: rgba(255, 255, 255, 0.78);
}
.hero-title {
  max-width: 780px;
  margin: 14px 0 18px;
  font-size: clamp(36px, 6vw, 56px);
  font-weight: 600;
  letter-spacing: -0.04em;
}
.origin-marker {
  background: #d7e5dc;
  box-shadow: none;
}
.dest-marker {
  background: #a9c6a9;
  box-shadow: none;
}
.meta-chip,
.action-btn.ghost {
  background: rgba(255, 255, 255, 0.08);
  border-color: rgba(255, 255, 255, 0.13);
}
.action-btn {
  min-height: 42px;
  border-radius: 12px;
}
.action-btn.primary {
  background: #f5f1e8;
  color: #234c5a;
  box-shadow: none;
}
.action-btn.primary:hover {
  background: #ffffff;
  box-shadow: none;
}
.map-section {
  background: var(--color-bg);
}
.map-section-inner {
  padding-top: 36px;
}
.section-header-bar {
  background: var(--color-secondary);
}
.day-content {
  background: rgba(251, 250, 246, 0.92);
  border: 1px solid var(--color-border-subtle);
  border-radius: 20px;
  box-shadow: none;
}
.day-content:hover {
  border-color: rgba(102, 139, 104, 0.35);
  box-shadow: var(--shadow-md);
}
.day-badge {
  box-shadow: none !important;
}
.segment-item,
.poi-card {
  border-radius: 14px;
}
</style>
