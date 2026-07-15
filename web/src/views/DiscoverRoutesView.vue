<template>
  <div class="routes-page">
    <!-- Cinematic Hero -->
    <header class="routes-hero">
      <div class="hero-texture"></div>
      <div class="hero-grid-overlay"></div>
      <div class="hero-content">
        <button class="back-btn" @click="$router.push('/')">
          <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
            <path d="M19 12H5M12 19l-7-7 7-7"/>
          </svg>
          返回
        </button>
        <router-link :to="{ name: 'ContentSources' }" class="nav-link">
          <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M2 2 L14 2 L14 11 L8 14 L2 11 Z"/>
          </svg>
          攻略来源
        </router-link>
        <div class="hero-eyebrow">自驾精选</div>
        <h1 class="hero-title">精选自驾路线</h1>
        <p class="hero-subtitle">每一条路线，都是一段值得出发的故事</p>
        <div class="hero-rule"></div>
      </div>
    </header>

    <!-- Route Cards -->
    <div class="routes-body">
      <div v-if="loading" class="loading-state">
        <div class="loading-spinner"></div>
        <p class="loading-text">正在精选路线...</p>
      </div>

      <div v-else-if="routes.length" class="routes-list">
        <article
          v-for="(route, idx) in routes"
          :key="route.id"
          class="route-card slide-up"
          :style="{ animationDelay: `${idx * 0.08}s` }"
          @click="startPlanning(route)"
        >
          <!-- Left Accent Bar -->
          <div class="card-accent" :style="{ background: accentGradient(idx) }"></div>

          <div class="card-body">
            <!-- Editorial Number + Route Line -->
            <div class="card-top">
              <span class="card-number">{{ String(idx + 1).padStart(2, '0') }}</span>
              <div class="card-route-line">
                <span class="route-origin">
                  <span class="point-dot"></span>
                  {{ route.origin_name }}
                </span>
                <span class="route-connector">
                  <span class="connector-dash"></span>
                  <svg viewBox="0 0 10 8" width="10" height="8"><polygon points="0,0 10,4 0,8" fill="currentColor"/></svg>
                </span>
                <span class="route-destination">
                  <span class="point-dot dest"></span>
                  {{ route.destination_name }}
                </span>
              </div>
              <!-- Compact Quality Badge -->
              <span
                v-if="qualityMap[route.id]"
                class="quality-badge"
                :class="qualityTier(qualityMap[route.id].overall_score)"
                @click.stop
              >
                <svg viewBox="0 0 24 24" width="12" height="12" fill="currentColor"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg>
                {{ qualityMap[route.id].overall_score }}
                <span v-if="qualityMap[route.id].review_count" class="quality-count">{{ qualityMap[route.id].review_count }}条评价</span>
              </span>
            </div>

            <!-- Title & Subtitle -->
            <h3 class="card-title">{{ route.title }}</h3>
            <p v-if="route.subtitle" class="card-subtitle">{{ route.subtitle }}</p>

            <!-- Metadata Bar -->
            <div class="card-meta-bar">
              <span v-if="route.total_distance_km" class="meta-chip">
                <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
                  <path d="M3 12h4l3-9 4 18 3-9h4"/>
                </svg>
                {{ route.total_distance_km }} km
              </span>
              <span v-if="route.total_days" class="meta-chip">
                <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
                  <rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/>
                </svg>
                {{ route.total_days }}天行程
              </span>
              <!-- Quality detail chips when available -->
              <span v-if="qualityMap[route.id]?.scenery_score" class="meta-chip quality-detail">
                <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
                  <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/>
                </svg>
                风景 {{ qualityMap[route.id].scenery_score }}
              </span>
              <span v-if="qualityMap[route.id]?.safety_score" class="meta-chip quality-detail">
                <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
                  <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
                </svg>
                安全 {{ qualityMap[route.id].safety_score }}
              </span>
            </div>

            <!-- Description -->
            <p v-if="route.description" class="card-desc">{{ route.description }}</p>

            <!-- Highlights as editorial callouts -->
            <div v-if="route.highlights && route.highlights.length" class="card-highlights">
              <div v-for="h in route.highlights" :key="h" class="highlight-item">
                <span class="highlight-bullet" :style="{ background: accentColor(idx) }"></span>
                {{ h }}
              </div>
            </div>

            <!-- Tags + CTA -->
            <div class="card-footer">
              <div class="card-footer-left">
                <div v-if="route.tags && route.tags.length" class="card-tags">
                  <span v-for="t in route.tags" :key="t" class="card-tag">{{ t }}</span>
                </div>
                <!-- Evidence Toggle -->
                <button
                  class="evidence-toggle"
                  @click.stop="toggleEvidence(route.id)"
                >
                  <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
                    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                    <polyline points="14 2 14 8 20 8"/>
                    <line x1="16" y1="13" x2="8" y2="13"/>
                    <line x1="16" y1="17" x2="8" y2="17"/>
                  </svg>
                  {{ expandedEvidence.has(route.id) ? '收起来源' : '查看来源' }}
                  <svg
                    class="evidence-chevron"
                    :class="{ open: expandedEvidence.has(route.id) }"
                    viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"
                  >
                    <path d="M6 9l6 6 6-6"/>
                  </svg>
                </button>
              </div>
              <span class="plan-cta">
                开始规划
                <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
                  <path d="M5 12h14M12 5l7 7-7 7"/>
                </svg>
              </span>
            </div>

            <!-- Evidence Panel (expandable, NOT inside the click zone for planning) -->
            <Transition name="evidence">
              <div v-if="expandedEvidence.has(route.id)" class="evidence-panel" @click.stop>
                <div v-if="evidenceLoading.has(route.id)" class="evidence-loading">
                  <div class="loading-spinner small"></div>
                  <span>加载来源...</span>
                </div>
                <div v-else-if="evidenceMap[route.id]?.length" class="evidence-list">
                  <div v-for="ev in evidenceMap[route.id]" :key="ev.id" class="evidence-item">
                    <div class="evidence-type-badge" :class="ev.evidence_type">
                      {{ evidenceTypeLabel(ev.evidence_type) }}
                    </div>
                    <div class="evidence-content">
                      <h4 class="evidence-title">
                        {{ ev.title }}
                        <a
                          v-if="ev.source_url"
                          :href="ev.source_url"
                          target="_blank"
                          rel="noopener noreferrer"
                          class="evidence-link"
                          @click.stop
                        >
                          <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
                            <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>
                            <polyline points="15 3 21 3 21 9"/>
                            <line x1="10" y1="14" x2="21" y2="3"/>
                          </svg>
                        </a>
                      </h4>
                      <p v-if="ev.source_name" class="evidence-source">{{ ev.source_name }}</p>
                      <p v-if="ev.summary" class="evidence-summary">{{ ev.summary }}</p>
                    </div>
                  </div>
                </div>
                <div v-else class="evidence-empty">暂无来源信息</div>
              </div>
            </Transition>
          </div>
        </article>
      </div>

      <div v-else class="empty-state">
        <div class="empty-icon-wrap">
          <svg viewBox="0 0 48 48" width="48" height="48" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" opacity="0.4">
            <path d="M6 36 L18 18 L28 28 L42 12"/>
            <circle cx="18" cy="18" r="2"/><circle cx="28" cy="28" r="2"/>
          </svg>
        </div>
        <h3 class="empty-heading">暂无推荐路线</h3>
        <p class="empty-sub">新的精选路线正在筹备中，敬请期待</p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { routeApi, chatApi, evidenceApi } from '@/api'

interface RecommendedRoute {
  id: string
  title: string
  subtitle: string | null
  origin_name: string
  destination_name: string
  total_distance_km: number | null
  total_days: number | null
  highlights: string[] | null
  tags: string[] | null
  description: string | null
}

interface RouteQuality {
  id: string
  recommended_route_id: string
  overall_score: number | null
  scenery_score: number | null
  road_condition_score: number | null
  safety_score: number | null
  review_count: number
  summary: string | null
}

interface RouteEvidence {
  id: string
  recommended_route_id: string
  title: string
  summary: string | null
  source_url: string | null
  source_name: string | null
  evidence_type: 'review' | 'guide' | 'official'
  created_at: string | null
}

const ACCENT_PALETTE = [
  ['#234c5a', '#315f6d'],
  ['#668b68', '#7c9d7e'],
  ['#d97745', '#e28b60'],
]

function accentColor(idx: number): string {
  return ACCENT_PALETTE[idx % ACCENT_PALETTE.length][0]
}

function accentGradient(idx: number): string {
  const [a, b] = ACCENT_PALETTE[idx % ACCENT_PALETTE.length]
  return `linear-gradient(180deg, ${a}, ${b})`
}

function qualityTier(score: number | null): string {
  if (score == null) return ''
  if (score >= 4.5) return 'tier-excellent'
  if (score >= 3.5) return 'tier-good'
  return 'tier-fair'
}

function evidenceTypeLabel(type: string): string {
  const map: Record<string, string> = {
    review: '评价',
    guide: '攻略',
    official: '官方',
  }
  return map[type] ?? type
}

const router = useRouter()
const loading = ref(true)
const routes = ref<RecommendedRoute[]>([])

// Quality data keyed by route id
const qualityMap = reactive<Record<string, RouteQuality>>({})

// Evidence data keyed by route id
const evidenceMap = reactive<Record<string, RouteEvidence[]>>({})
const evidenceLoading = reactive(new Set<string>())
const expandedEvidence = reactive(new Set<string>())

onMounted(async () => {
  try {
    const { data } = await routeApi.list()
    routes.value = data ?? []
  } catch (e) {
    console.error('Failed to load routes:', e)
  } finally {
    loading.value = false
  }

  // Fetch quality for all routes in parallel (fire-and-forget)
  for (const route of routes.value) {
    fetchQuality(route.id)
  }
})

async function fetchQuality(routeId: string) {
  try {
    const { data } = await evidenceApi.getRouteQuality(routeId)
    if (data) qualityMap[routeId] = data
  } catch {
    // Quality is optional — silently skip
  }
}

async function toggleEvidence(routeId: string) {
  if (expandedEvidence.has(routeId)) {
    expandedEvidence.delete(routeId)
    return
  }
  expandedEvidence.add(routeId)

  // Lazy-load: fetch only once
  if (!evidenceMap[routeId] && !evidenceLoading.has(routeId)) {
    evidenceLoading.add(routeId)
    try {
      const { data } = await evidenceApi.getRouteEvidence(routeId)
      evidenceMap[routeId] = data ?? []
    } catch {
      evidenceMap[routeId] = []
    } finally {
      evidenceLoading.delete(routeId)
    }
  }
}

async function startPlanning(route: RecommendedRoute) {
  try {
    const { data } = await chatApi.createSession({
      title: `${route.origin_name} → ${route.destination_name} ${route.title}`,
      agent_type: 'planner',
    })
    router.push({ name: 'Chat', query: { session: data.id, prompt: `我想走${route.title}：从${route.origin_name}出发到${route.destination_name}，请帮我规划一下行程。` } })
  } catch {
    router.push({ name: 'Chat' })
  }
}
</script>

<style scoped>
.routes-page {
  min-height: 100vh;
  background: var(--color-bg);
}

/* ════════════════════════════════════════
   HERO — Cinematic Editorial Header
   ════════════════════════════════════════ */
.routes-hero {
  position: relative;
  padding: 36px 24px 52px;
  background: linear-gradient(160deg, #0c1220 0%, #162033 40%, #1a3048 70%, #1a3a4a 100%);
  color: #fff;
  overflow: hidden;
}
.hero-texture {
  position: absolute;
  inset: 0;
  background:
    radial-gradient(ellipse 80% 60% at 20% 80%, rgba(255,107,53,0.07) 0%, transparent 60%),
    radial-gradient(ellipse 60% 50% at 80% 20%, rgba(74,154,245,0.06) 0%, transparent 60%),
    radial-gradient(ellipse 40% 40% at 50% 50%, rgba(255,255,255,0.02) 0%, transparent 70%);
  pointer-events: none;
}
.hero-grid-overlay {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(255,255,255,0.03) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255,255,255,0.03) 1px, transparent 1px);
  background-size: 48px 48px;
  pointer-events: none;
}
.hero-content {
  position: relative;
  max-width: 640px;
  margin: 0 auto;
}
.back-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  background: rgba(255,255,255,0.08);
  border: 1px solid rgba(255,255,255,0.1);
  color: rgba(255,255,255,0.7);
  padding: 6px 14px;
  border-radius: 100px;
  font-size: 12px;
  cursor: pointer;
  margin-bottom: 24px;
  transition: var(--transition);
  letter-spacing: 0.02em;
}
.back-btn:hover {
  background: rgba(255,255,255,0.15);
  color: #fff;
  border-color: rgba(255,255,255,0.2);
}
.nav-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  background: rgba(255,255,255,0.08);
  border: 1px solid rgba(255,255,255,0.1);
  color: rgba(255,255,255,0.7);
  padding: 6px 14px;
  border-radius: 100px;
  font-size: 12px;
  text-decoration: none;
  cursor: pointer;
  margin-left: 8px;
  transition: var(--transition);
  letter-spacing: 0.02em;
}
.nav-link:hover {
  background: rgba(255,255,255,0.15);
  color: #fff;
  border-color: rgba(255,255,255,0.2);
}
.hero-eyebrow {
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.28em;
  color: var(--color-accent);
  text-transform: uppercase;
  margin-bottom: 10px;
}
.hero-title {
  font-size: 32px;
  font-weight: 800;
  letter-spacing: -0.02em;
  margin: 0 0 8px;
  line-height: 1.2;
}
.hero-subtitle {
  font-size: 15px;
  color: rgba(255,255,255,0.5);
  margin: 0 0 20px;
  font-weight: 300;
  letter-spacing: 0.01em;
}
.hero-rule {
  width: 40px;
  height: 3px;
  border-radius: 2px;
  background: linear-gradient(90deg, var(--color-accent), var(--color-accent-light));
}

/* ════════════════════════════════════════
   BODY
   ════════════════════════════════════════ */
.routes-body {
  max-width: 640px;
  margin: 0 auto;
  padding: 28px 16px 48px;
}

/* ════════════════════════════════════════
   ROUTE CARDS — Editorial Magazine Layout
   ════════════════════════════════════════ */
.routes-list {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.route-card {
  display: flex;
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  overflow: hidden;
  box-shadow: var(--shadow-sm);
  cursor: pointer;
  transition: transform 0.25s cubic-bezier(0.4, 0, 0.2, 1), box-shadow 0.25s cubic-bezier(0.4, 0, 0.2, 1);
  opacity: 0;
}
.route-card:hover {
  transform: translateY(-3px);
  box-shadow: 0 12px 32px -8px rgba(0, 0, 0, 0.12), 0 4px 8px -4px rgba(0, 0, 0, 0.06);
}

/* Left Accent Bar */
.card-accent {
  width: 5px;
  flex-shrink: 0;
}

.card-body {
  flex: 1;
  padding: 22px 22px 20px 20px;
  min-width: 0;
}

/* ── Top: Number + Route ── */
.card-top {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 12px;
  flex-wrap: wrap;
}
.card-number {
  font-size: 13px;
  font-weight: 800;
  color: rgba(0, 0, 0, 0.12);
  letter-spacing: 0.02em;
  flex-shrink: 0;
  font-variant-numeric: tabular-nums;
}
.card-route-line {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  font-weight: 600;
  color: var(--color-text);
  min-width: 0;
}
.route-origin,
.route-destination {
  display: flex;
  align-items: center;
  gap: 4px;
  white-space: nowrap;
}
.point-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--color-primary);
  flex-shrink: 0;
}
.point-dot.dest {
  background: var(--color-accent);
}
.route-connector {
  display: flex;
  align-items: center;
  gap: 2px;
  color: var(--color-text-secondary);
  opacity: 0.4;
  flex-shrink: 0;
}
.connector-dash {
  width: 20px;
  height: 1.5px;
  background: currentColor;
}

/* ── Quality Badge ── */
.quality-badge {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  margin-left: auto;
  padding: 3px 9px;
  border-radius: 100px;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.01em;
  white-space: nowrap;
}
.quality-badge.tier-excellent {
  background: rgba(16, 185, 129, 0.1);
  color: #10b981;
}
.quality-badge.tier-good {
  background: var(--color-primary-ghost);
  color: var(--color-primary);
}
.quality-badge.tier-fair {
  background: rgba(245, 158, 11, 0.1);
  color: #f59e0b;
}
.quality-count {
  font-weight: 400;
  opacity: 0.7;
  font-size: 10px;
  margin-left: 2px;
}

/* ── Title & Subtitle ── */
.card-title {
  font-size: 20px;
  font-weight: 700;
  color: var(--color-text);
  margin: 0 0 4px;
  line-height: 1.35;
  letter-spacing: -0.01em;
}
.card-subtitle {
  font-size: 14px;
  color: var(--color-text-secondary);
  margin: 0 0 14px;
  line-height: 1.5;
  font-weight: 400;
}

/* ── Metadata Bar ── */
.card-meta-bar {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 14px;
}
.meta-chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 12px;
  font-weight: 500;
  color: var(--color-text-secondary);
  background: var(--color-bg);
  padding: 4px 10px;
  border-radius: 100px;
}
.meta-chip svg {
  opacity: 0.5;
}
.meta-chip.quality-detail {
  background: rgba(26, 115, 232, 0.04);
  color: var(--color-primary);
}
.meta-chip.quality-detail svg {
  opacity: 0.6;
}

/* ── Description ── */
.card-desc {
  font-size: 13px;
  color: var(--color-text-secondary);
  line-height: 1.7;
  margin: 0 0 14px;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

/* ── Highlights — Editorial Callouts ── */
.card-highlights {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 14px;
  margin-bottom: 16px;
}
.highlight-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--color-text);
  font-weight: 500;
}
.highlight-bullet {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  flex-shrink: 0;
}

/* ── Footer: Tags + Evidence + CTA ── */
.card-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-top: 14px;
  border-top: 1px solid var(--color-border);
}
.card-footer-left {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  min-width: 0;
}
.card-tags {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}
.card-tag {
  font-size: 11px;
  padding: 2px 9px;
  border-radius: 100px;
  background: rgba(26, 115, 232, 0.06);
  color: var(--color-primary);
  font-weight: 500;
  letter-spacing: 0.01em;
}
.plan-cta {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  font-weight: 600;
  color: var(--color-accent);
  white-space: nowrap;
  transition: gap 0.2s ease;
  flex-shrink: 0;
}
.route-card:hover .plan-cta {
  gap: 8px;
}

/* ── Evidence Toggle ── */
.evidence-toggle {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  font-weight: 500;
  color: var(--color-text-secondary);
  background: none;
  border: 1px solid var(--color-border);
  padding: 3px 10px;
  border-radius: 100px;
  cursor: pointer;
  transition: color 0.2s, border-color 0.2s, background 0.2s;
}
.evidence-toggle:hover {
  color: var(--color-primary);
  border-color: var(--color-primary);
  background: rgba(26, 115, 232, 0.04);
}
.evidence-chevron {
  transition: transform 0.2s ease;
}
.evidence-chevron.open {
  transform: rotate(180deg);
}

/* ── Evidence Panel ── */
.evidence-panel {
  margin-top: 14px;
  padding: 14px;
  background: var(--color-bg);
  border-radius: var(--radius-lg, 12px);
  border: 1px solid var(--color-border);
}
.evidence-loading {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: var(--color-text-secondary);
  padding: 8px 0;
}
.evidence-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.evidence-item {
  display: flex;
  gap: 10px;
}
.evidence-type-badge {
  flex-shrink: 0;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.02em;
  height: fit-content;
  margin-top: 2px;
}
.evidence-type-badge.review {
  background: rgba(245, 158, 11, 0.1);
  color: #d97706;
}
.evidence-type-badge.guide {
  background: var(--color-primary-ghost);
  color: var(--color-primary);
}
.evidence-type-badge.official {
  background: rgba(16, 185, 129, 0.1);
  color: #10b981;
}
.evidence-content {
  min-width: 0;
  flex: 1;
}
.evidence-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  font-weight: 600;
  color: var(--color-text);
  margin: 0 0 3px;
  line-height: 1.4;
}
.evidence-link {
  display: inline-flex;
  color: var(--color-text-secondary);
  transition: color 0.2s;
  flex-shrink: 0;
}
.evidence-link:hover {
  color: var(--color-primary);
}
.evidence-source {
  font-size: 11px;
  color: var(--color-text-secondary);
  margin: 0 0 4px;
  opacity: 0.7;
}
.evidence-summary {
  font-size: 12px;
  color: var(--color-text-secondary);
  margin: 0;
  line-height: 1.6;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.evidence-empty {
  font-size: 12px;
  color: var(--color-text-secondary);
  opacity: 0.6;
  text-align: center;
  padding: 8px 0;
}

/* Evidence expand/collapse transition */
.evidence-enter-active,
.evidence-leave-active {
  transition: all 0.25s ease;
  overflow: hidden;
}
.evidence-enter-from,
.evidence-leave-to {
  opacity: 0;
  max-height: 0;
  margin-top: 0;
  padding-top: 0;
  padding-bottom: 0;
}
.evidence-enter-to,
.evidence-leave-from {
  max-height: 600px;
}

/* ════════════════════════════════════════
   LOADING STATE
   ════════════════════════════════════════ */
.loading-state {
  text-align: center;
  padding: 80px 20px;
  color: var(--color-text-secondary);
}
.loading-spinner {
  width: 28px;
  height: 28px;
  border: 2.5px solid var(--color-border);
  border-top-color: var(--color-primary);
  border-radius: 50%;
  margin: 0 auto 16px;
  animation: spin 0.7s linear infinite;
}
.loading-spinner.small {
  width: 14px;
  height: 14px;
  border-width: 2px;
  margin: 0;
}
.loading-text {
  font-size: 13px;
  letter-spacing: 0.02em;
}
@keyframes spin {
  to { transform: rotate(360deg); }
}

/* ════════════════════════════════════════
   EMPTY STATE
   ════════════════════════════════════════ */
.empty-state {
  text-align: center;
  padding: 80px 20px;
}
.empty-icon-wrap {
  margin-bottom: 16px;
  color: var(--color-text-secondary);
}
.empty-heading {
  font-size: 17px;
  font-weight: 600;
  color: var(--color-text);
  margin: 0 0 6px;
}
.empty-sub {
  font-size: 13px;
  color: var(--color-text-secondary);
  margin: 0;
}

/* ════════════════════════════════════════
   RESPONSIVE
   ════════════════════════════════════════ */
@media (max-width: 480px) {
  .routes-hero {
    padding: 28px 16px 40px;
  }
  .hero-title {
    font-size: 26px;
  }
  .hero-subtitle {
    font-size: 14px;
  }
  .routes-body {
    padding: 20px 12px 40px;
  }
  .card-body {
    padding: 18px 16px 16px 14px;
  }
  .card-title {
    font-size: 18px;
  }
  .card-top {
    flex-wrap: wrap;
    gap: 8px;
  }
  .card-footer-left {
    gap: 6px;
  }
}
/* ── Brand v1 ── */
.routes-page {
  background: radial-gradient(circle at 88% 4%, rgba(102, 139, 104, 0.10), transparent 28%), var(--color-bg);
}
.routes-hero { padding: 36px 24px 28px; background: transparent; color: var(--color-text); }
.hero-texture, .hero-grid-overlay { display: none; }
.hero-content, .routes-body { max-width: 1080px; }
.back-btn, .nav-link {
  min-height: 38px;
  padding: 8px 13px;
  background: rgba(251, 250, 246, 0.74);
  border: 1px solid var(--color-border);
  border-radius: 12px;
  color: var(--color-text-secondary);
}
.back-btn:hover, .nav-link:hover { background: var(--color-surface); color: var(--color-primary); border-color: rgba(35, 76, 90, 0.3); }
.hero-eyebrow { margin-top: 32px; color: var(--color-secondary); letter-spacing: 0.16em; }
.hero-title { font-size: clamp(38px, 6vw, 56px); font-weight: 600; color: var(--color-text); letter-spacing: -0.04em; }
.hero-subtitle { font-size: 16px; color: var(--color-text-secondary); }
.hero-rule { background: var(--color-secondary); }
.routes-body { padding: 14px 24px 72px; }
.routes-list { gap: 20px; }
.route-card {
  background: rgba(251, 250, 246, 0.92);
  border: 1px solid var(--color-border-subtle);
  border-radius: 22px;
  box-shadow: none;
}
.route-card:hover { border-color: rgba(102, 139, 104, 0.38); box-shadow: var(--shadow-md); transform: translateY(-3px); }
.card-accent { display: none; }
.card-body { padding: 28px 30px; }
.card-number { color: rgba(35, 76, 90, 0.22); font-family: 'Noto Serif SC', 'Songti SC', serif; }
.point-dot { background: var(--color-primary); }
.point-dot.dest { background: var(--color-secondary); }
.quality-badge, .quality-badge.tier-excellent, .quality-badge.tier-good {
  background: var(--color-secondary-ghost);
  color: #527656;
  border-color: rgba(102, 139, 104, 0.20);
}
.card-title {
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: clamp(24px, 3vw, 30px);
  font-weight: 600;
  color: var(--color-text);
}
.meta-chip, .card-tag { background: var(--color-surface-muted); border-color: transparent; color: var(--color-text-secondary); }
.highlight-bullet { background: var(--color-secondary) !important; }
.plan-cta { color: var(--color-primary); }
.evidence-toggle:hover { color: var(--color-primary); background: var(--color-primary-ghost); }
.evidence-panel { background: var(--color-surface-warm); border-color: var(--color-border-subtle); border-radius: 16px; }
@media (max-width: 640px) {
  .routes-hero, .routes-body { padding-left: 16px; padding-right: 16px; }
  .card-body { padding: 22px 18px; }
}
</style>
