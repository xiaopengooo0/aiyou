<template>
  <div class="sources-page">
    <!-- Cinematic Hero -->
    <header class="sources-hero">
      <div class="hero-texture"></div>
      <div class="hero-grid-overlay"></div>
      <div class="hero-content">
        <button class="back-btn" @click="$router.push('/')">
          <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
            <path d="M19 12H5M12 19l-7-7 7-7"/>
          </svg>
          返回
        </button>
        <div class="hero-eyebrow">EVIDENCE PIPELINE</div>
        <h1 class="hero-title">攻略来源</h1>
        <p class="hero-subtitle">汇聚多平台旅行内容，发现值得信赖的出行参考</p>
        <div class="hero-rule"></div>
      </div>
    </header>

    <div class="sources-body">
      <!-- Filter Chips -->
      <div class="filter-bar">
        <button
          v-for="f in filterOptions"
          :key="f.value"
          class="filter-chip"
          :class="{ active: activeFilter === f.value }"
          @click="setFilter(f.value)"
        >
          <span class="filter-dot" v-if="f.value !== 'all'" :style="{ background: f.color }"></span>
          {{ f.label }}
        </button>
      </div>

      <!-- Loading State -->
      <div v-if="loading" class="loading-state">
        <div class="loading-spinner"></div>
        <p class="loading-text">正在收集内容来源...</p>
      </div>

      <!-- Error State -->
      <div v-else-if="errorMsg" class="state-card error-state">
        <div class="state-icon-wrap">
          <svg viewBox="0 0 48 48" width="48" height="48" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" opacity="0.6">
            <circle cx="24" cy="24" r="20"/>
            <line x1="24" y1="16" x2="24" y2="28"/>
            <circle cx="24" cy="33" r="1.5" fill="currentColor" stroke="none"/>
          </svg>
        </div>
        <h3 class="state-heading">加载遇到了问题</h3>
        <p class="state-desc">{{ errorMsg }}</p>
      </div>

      <!-- Source Cards -->
      <div v-else-if="filteredSources.length" class="sources-list">
        <div class="results-count">共 {{ filteredSources.length }} 个来源</div>
        <article
          v-for="(src, idx) in filteredSources"
          :key="src.id"
          class="source-card slide-up"
          :style="{ animationDelay: `${idx * 0.06}s` }"
        >
          <div class="card-accent" :style="{ background: typeGradient(src.source_type) }"></div>
          <div class="card-body">
            <!-- Top: Type Badge + Status -->
            <div class="card-top">
              <div class="type-badge" :style="{ background: typeGhost(src.source_type), color: typeColor(src.source_type) }">
                <svg viewBox="0 0 16 16" width="12" height="12" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M2 2 L14 2 L14 11 L8 14 L2 11 Z"/>
                </svg>
                {{ typeLabel(src.source_type) }}
              </div>
              <div class="card-top-right">
                <span v-if="src.freshness" class="freshness-indicator" :class="src.freshness">
                  <span class="freshness-dot"></span>
                  {{ freshnessLabel(src.freshness) }}
                </span>
                <span v-if="src.status !== 'active'" class="status-badge" :class="src.status">
                  {{ src.status === 'archived' ? '已归档' : '链接失效' }}
                </span>
              </div>
            </div>

            <!-- Title -->
            <h3 class="card-title">
              {{ src.title }}
              <a
                v-if="src.url"
                :href="src.url"
                target="_blank"
                rel="noopener noreferrer"
                class="title-link"
                @click.stop
              >
                <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
                  <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>
                  <polyline points="15 3 21 3 21 9"/>
                  <line x1="10" y1="14" x2="21" y2="3"/>
                </svg>
              </a>
            </h3>

            <!-- Author + Date -->
            <div class="card-meta-bar">
              <span v-if="src.author" class="meta-chip">
                <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
                  <circle cx="12" cy="7" r="4"/>
                </svg>
                {{ src.author }}
              </span>
              <span v-if="src.published_at" class="meta-chip">
                <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
                  <rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/>
                </svg>
                {{ formatDate(src.published_at) }}
              </span>
            </div>

            <!-- Summary -->
            <p v-if="src.summary" class="card-desc">{{ src.summary }}</p>

            <!-- Expand Toggle -->
            <div class="card-footer">
              <button class="expand-toggle" @click.stop="toggleExpand(src.id)">
                <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
                  <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                  <polyline points="14 2 14 8 20 8"/>
                  <line x1="16" y1="13" x2="8" y2="13"/>
                  <line x1="16" y1="17" x2="8" y2="17"/>
                </svg>
                {{ expandedIds.has(src.id) ? '收起详情' : '查看关联' }}
                <svg
                  class="expand-chevron"
                  :class="{ open: expandedIds.has(src.id) }"
                  viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"
                >
                  <path d="M6 9l6 6 6-6"/>
                </svg>
              </button>
            </div>

            <!-- Expanded Detail Panel -->
            <Transition name="evidence">
              <div v-if="expandedIds.has(src.id)" class="detail-panel" @click.stop>
                <div v-if="expandLoading.has(src.id)" class="detail-loading">
                  <div class="loading-spinner small"></div>
                  <span>加载关联内容...</span>
                </div>
                <template v-else>
                  <!-- Articles -->
                  <div v-if="articlesMap[src.id]?.length" class="detail-section">
                    <div class="detail-section-title">
                      <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
                        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                        <polyline points="14 2 14 8 20 8"/>
                      </svg>
                      关联文章 ({{ articlesMap[src.id].length }})
                      <a v-if="src.url" :href="src.url" target="_blank" rel="noopener noreferrer" class="detail-link" @click.stop>
                        <svg viewBox="0 0 24 24" width="11" height="11" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
                          <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>
                          <polyline points="15 3 21 3 21 9"/>
                          <line x1="10" y1="14" x2="21" y2="3"/>
                        </svg>
                        查看原文
                      </a>
                    </div>
                    <div v-for="art in articlesMap[src.id]" :key="art.id" class="detail-item">
                      <div class="detail-item-meta">
                        <span v-if="art.word_count" class="meta-chip">
                          {{ art.word_count.toLocaleString() }} 字
                        </span>
                        <span v-if="art.key_points?.length" class="meta-chip">
                          {{ art.key_points.length }} 个要点
                        </span>
                      </div>
                      <p v-if="art.body_text" class="detail-item-summary">{{ art.body_text.slice(0, 200) }}{{ art.body_text.length > 200 ? '...' : '' }}</p>
                      <div v-if="art.key_points?.length" class="detail-item-keypoints">
                        <span v-for="kp in art.key_points" :key="kp" class="kp-tag">{{ kp }}</span>
                      </div>
                    </div>
                  </div>
                  <!-- Videos -->
                  <div v-if="videosMap[src.id]?.length" class="detail-section">
                    <div class="detail-section-title">
                      <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
                        <polygon points="5 3 19 12 5 21 5 3"/>
                      </svg>
                      关联视频 ({{ videosMap[src.id].length }})
                      <a v-if="src.url" :href="src.url" target="_blank" rel="noopener noreferrer" class="detail-link" @click.stop>
                        <svg viewBox="0 0 24 24" width="11" height="11" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
                          <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>
                          <polyline points="15 3 21 3 21 9"/>
                          <line x1="10" y1="14" x2="21" y2="3"/>
                        </svg>
                        查看原文
                      </a>
                    </div>
                    <div v-for="vid in videosMap[src.id]" :key="vid.id" class="detail-item">
                      <div class="detail-item-meta">
                        <span v-if="vid.platform" class="meta-chip">
                          {{ vid.platform }}
                        </span>
                        <span v-if="vid.video_id" class="meta-chip mono">
                          {{ vid.video_id }}
                        </span>
                        <span v-if="vid.duration_seconds" class="meta-chip">
                          {{ Math.floor(vid.duration_seconds / 60) }}分{{ vid.duration_seconds % 60 }}秒
                        </span>
                      </div>
                    </div>
                  </div>
                  <!-- No associated content -->
                  <div v-if="!articlesMap[src.id]?.length && !videosMap[src.id]?.length" class="detail-empty">
                    暂无关联的文章或视频
                  </div>
                </template>
              </div>
            </Transition>
          </div>
        </article>
      </div>

      <!-- Empty State -->
      <div v-else class="empty-state">
        <div class="empty-icon-wrap">
          <svg viewBox="0 0 48 48" width="48" height="48" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" opacity="0.4">
            <path d="M6 12 L6 36 L42 36 L42 12 Z"/>
            <path d="M6 12 L24 24 L42 12"/>
          </svg>
        </div>
        <h3 class="empty-heading">暂无内容来源</h3>
        <p class="empty-sub">新的旅行攻略来源正在收集中</p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { contentApi } from '@/api'
import type { ContentSource, ContentArticle, ContentVideo } from '@/types'

const TYPE_STYLES: Record<string, { label: string; color: string }> = {
  official: { label: '官方', color: '#668b68' },
  article: { label: '文章', color: '#234c5a' },
  video: { label: '视频', color: '#7c7865' },
  blog: { label: '博客', color: '#d97745' },
  social: { label: '社交', color: '#8a6f62' },
  mixed: { label: '综合', color: '#647c77' },
}

const filterOptions = [
  { value: 'all', label: '全部', color: '' },
  { value: 'official', label: '官方', color: TYPE_STYLES.official.color },
  { value: 'article', label: '文章', color: TYPE_STYLES.article.color },
  { value: 'video', label: '视频', color: TYPE_STYLES.video.color },
  { value: 'blog', label: '博客', color: TYPE_STYLES.blog.color },
  { value: 'social', label: '社交', color: TYPE_STYLES.social.color },
]

const loading = ref(true)
const errorMsg = ref('')
const sources = ref<ContentSource[]>([])
const activeFilter = ref('all')

// Expanded card state
const expandedIds = reactive(new Set<string>())
const expandLoading = reactive(new Set<string>())
const articlesMap = reactive<Record<string, ContentArticle[]>>({})
const videosMap = reactive<Record<string, ContentVideo[]>>({})

const filteredSources = computed(() => {
  if (activeFilter.value === 'all') return sources.value
  return sources.value.filter(s => s.source_type === activeFilter.value)
})

function setFilter(value: string) {
  activeFilter.value = value
}

function typeColor(type: string): string {
  return TYPE_STYLES[type]?.color ?? 'var(--color-primary)'
}

function typeGradient(type: string): string {
  const c = typeColor(type)
  return `linear-gradient(180deg, ${c}, ${c}dd)`
}

function typeGhost(type: string): string {
  const c = typeColor(type)
  return `${c}14`
}

function typeLabel(type: string): string {
  return TYPE_STYLES[type]?.label ?? type
}

function freshnessLabel(f: string): string {
  const map: Record<string, string> = { fresh: '最新', stale: '较旧', outdated: '过时' }
  return map[f] ?? f
}

function formatDate(iso: string | null): string {
  if (!iso) return ''
  const d = new Date(iso)
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

async function toggleExpand(sourceId: string) {
  if (expandedIds.has(sourceId)) {
    expandedIds.delete(sourceId)
    return
  }
  expandedIds.add(sourceId)

  // Lazy-load: fetch only once
  if (!articlesMap[sourceId] && !videosMap[sourceId] && !expandLoading.has(sourceId)) {
    expandLoading.add(sourceId)
    try {
      const [articlesRes, videosRes] = await Promise.all([
        contentApi.getArticles(sourceId),
        contentApi.getVideos(sourceId),
      ])
      articlesMap[sourceId] = articlesRes.data ?? []
      videosMap[sourceId] = videosRes.data ?? []
    } catch {
      articlesMap[sourceId] = []
      videosMap[sourceId] = []
    } finally {
      expandLoading.delete(sourceId)
    }
  }
}

onMounted(async () => {
  try {
    const { data } = await contentApi.getSources()
    sources.value = data ?? []
  } catch (e) {
    console.error('Failed to load content sources:', e)
    errorMsg.value = '无法加载内容来源，请稍后再试。'
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.sources-page {
  min-height: 100vh;
  background: var(--color-bg);
}

/* ════════════════════════════════════════
   HERO — Cinematic Editorial Header
   ════════════════════════════════════════ */
.sources-hero {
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
    radial-gradient(ellipse 80% 60% at 20% 80%, rgba(232, 116, 42, 0.07) 0%, transparent 60%),
    radial-gradient(ellipse 60% 50% at 80% 20%, rgba(74, 154, 245, 0.06) 0%, transparent 60%),
    radial-gradient(ellipse 40% 40% at 50% 50%, rgba(255, 255, 255, 0.02) 0%, transparent 70%);
  pointer-events: none;
}
.hero-grid-overlay {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(255, 255, 255, 0.03) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255, 255, 255, 0.03) 1px, transparent 1px);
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
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.1);
  color: rgba(255, 255, 255, 0.7);
  padding: 6px 14px;
  border-radius: 100px;
  font-size: 12px;
  cursor: pointer;
  margin-bottom: 24px;
  transition: var(--transition);
  letter-spacing: 0.02em;
}
.back-btn:hover {
  background: rgba(255, 255, 255, 0.15);
  color: #fff;
  border-color: rgba(255, 255, 255, 0.2);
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
  color: rgba(255, 255, 255, 0.5);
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
.sources-body {
  max-width: 640px;
  margin: 0 auto;
  padding: 0 16px 48px;
}

/* ════════════════════════════════════════
   FILTER BAR
   ════════════════════════════════════════ */
.filter-bar {
  display: flex;
  gap: 8px;
  padding: 24px 0 16px;
  flex-wrap: wrap;
}
.filter-chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 6px 14px;
  border-radius: 100px;
  border: 1px solid var(--color-border);
  background: var(--color-surface);
  font-size: 12px;
  font-weight: 500;
  color: var(--color-text-secondary);
  cursor: pointer;
  transition: var(--transition);
  font-family: inherit;
}
.filter-chip:hover {
  border-color: var(--color-primary);
  color: var(--color-primary);
  background: var(--color-primary-ghost);
}
.filter-chip.active {
  background: var(--color-primary);
  color: #fff;
  border-color: var(--color-primary);
}
.filter-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  flex-shrink: 0;
}
.filter-chip.active .filter-dot {
  background: #fff !important;
}

/* ════════════════════════════════════════
   SOURCE CARDS
   ════════════════════════════════════════ */
.sources-list {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.results-count {
  font-size: 12px;
  color: var(--color-text-muted);
  font-weight: 500;
  padding-left: 2px;
  margin-bottom: 2px;
}

.source-card {
  display: flex;
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  overflow: hidden;
  box-shadow: var(--shadow-sm);
  opacity: 0;
  transition: transform 0.25s cubic-bezier(0.4, 0, 0.2, 1), box-shadow 0.25s cubic-bezier(0.4, 0, 0.2, 1);
}
.source-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 24px -6px rgba(0, 0, 0, 0.1), 0 4px 8px -4px rgba(0, 0, 0, 0.05);
}

.card-accent {
  width: 4px;
  flex-shrink: 0;
}

.card-body {
  flex: 1;
  padding: 20px 20px 16px;
  min-width: 0;
}

/* ── Top: Badge + Status ── */
.card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 12px;
}
.card-top-right {
  display: flex;
  align-items: center;
  gap: 8px;
}
.type-badge {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 11px;
  font-weight: 600;
  padding: 3px 10px;
  border-radius: 100px;
  letter-spacing: 0.02em;
}
.freshness-indicator {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 10px;
  font-weight: 500;
  color: var(--color-text-muted);
}
.freshness-dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
}
.freshness-indicator.fresh .freshness-dot {
  background: #10b981;
}
.freshness-indicator.fresh {
  color: #10b981;
}
.freshness-indicator.stale .freshness-dot {
  background: #f59e0b;
}
.freshness-indicator.stale {
  color: #d97706;
}
.freshness-indicator.outdated .freshness-dot {
  background: #9ca3af;
}
.freshness-indicator.outdated {
  color: #9ca3af;
}
.status-badge {
  font-size: 10px;
  font-weight: 500;
  padding: 2px 8px;
  border-radius: 100px;
}
.status-badge.archived {
  background: rgba(107, 114, 128, 0.1);
  color: #6b7280;
}
.status-badge.broken {
  background: rgba(239, 68, 68, 0.1);
  color: #ef4444;
}

/* ── Title ── */
.card-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 17px;
  font-weight: 700;
  color: var(--color-text);
  margin: 0 0 10px;
  line-height: 1.35;
  letter-spacing: -0.01em;
}
.title-link {
  display: inline-flex;
  color: var(--color-text-muted);
  transition: color 0.2s;
  flex-shrink: 0;
}
.title-link:hover {
  color: var(--color-primary);
}

/* ── Metadata ── */
.card-meta-bar {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 12px;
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
.meta-chip.mono {
  font-family: 'SF Mono', 'Consolas', monospace;
  font-size: 11px;
}

/* ── Detail Item Meta ── */
.detail-item-meta {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 8px;
}

/* ── Key Points ── */
.detail-item-keypoints {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  margin-top: 8px;
}
.kp-tag {
  font-size: 11px;
  font-weight: 500;
  color: var(--color-accent);
  background: color-mix(in srgb, var(--color-accent) 12%, transparent);
  padding: 2px 8px;
  border-radius: 4px;
}

/* ── Summary ── */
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

/* ── Footer: Expand Toggle ── */
.card-footer {
  padding-top: 12px;
  border-top: 1px solid var(--color-border);
}
.expand-toggle {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 11px;
  font-weight: 500;
  color: var(--color-text-secondary);
  background: none;
  border: 1px solid var(--color-border);
  padding: 4px 10px;
  border-radius: 100px;
  cursor: pointer;
  transition: color 0.2s, border-color 0.2s, background 0.2s;
}
.expand-toggle:hover {
  color: var(--color-primary);
  border-color: var(--color-primary);
  background: var(--color-primary-ghost);
}
.expand-chevron {
  transition: transform 0.2s ease;
}
.expand-chevron.open {
  transform: rotate(180deg);
}

/* ── Expanded Detail Panel ── */
.detail-panel {
  margin-top: 14px;
  padding: 14px;
  background: var(--color-bg);
  border-radius: var(--radius-lg);
  border: 1px solid var(--color-border);
}
.detail-loading {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: var(--color-text-secondary);
  padding: 8px 0;
}
.detail-section {
  margin-bottom: 14px;
}
.detail-section:last-child {
  margin-bottom: 0;
}
.detail-section-title {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 12px;
  font-weight: 600;
  color: var(--color-text-secondary);
  margin-bottom: 10px;
  letter-spacing: 0.01em;
}
.detail-item {
  padding: 10px 12px;
  background: var(--color-surface);
  border-radius: var(--radius-sm);
  margin-bottom: 8px;
}
.detail-item:last-child {
  margin-bottom: 0;
}
.detail-item-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  font-weight: 600;
  color: var(--color-text);
  margin-bottom: 4px;
  line-height: 1.4;
}
.detail-link {
  display: inline-flex;
  color: var(--color-text-muted);
  transition: color 0.2s;
  flex-shrink: 0;
}
.detail-link:hover {
  color: var(--color-primary);
}
.detail-item-summary {
  font-size: 12px;
  color: var(--color-text-secondary);
  margin: 0 0 6px;
  line-height: 1.6;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.detail-empty {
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
  max-height: 800px;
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
   STATE CARDS (Error)
   ════════════════════════════════════════ */
.state-card {
  text-align: center;
  padding: 60px 24px;
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-sm);
  margin-top: 20px;
}
.error-state {
  background: rgba(232, 116, 42, 0.04);
  border: 1px solid rgba(232, 116, 42, 0.12);
  box-shadow: none;
}
.state-icon-wrap {
  margin-bottom: 16px;
  color: var(--color-text-muted);
}
.error-state .state-icon-wrap {
  color: var(--color-accent);
}
.state-heading {
  font-size: 17px;
  font-weight: 700;
  color: var(--color-text);
  margin: 0 0 6px;
  letter-spacing: -0.01em;
}
.error-state .state-heading {
  color: #9a3412;
}
.state-desc {
  font-size: 14px;
  color: var(--color-text-secondary);
  margin: 0;
  line-height: 1.6;
  max-width: 320px;
  margin-left: auto;
  margin-right: auto;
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
  .sources-hero {
    padding: 28px 16px 40px;
  }
  .hero-title {
    font-size: 26px;
  }
  .hero-subtitle {
    font-size: 14px;
  }
  .sources-body {
    padding: 0 12px 40px;
  }
  .card-body {
    padding: 16px 14px 14px;
  }
  .card-title {
    font-size: 15px;
  }
  .filter-bar {
    gap: 6px;
    padding-top: 20px;
  }
  .filter-chip {
    padding: 5px 10px;
    font-size: 11px;
  }
}
/* ── Brand v1 ── */
.sources-page {
  background: radial-gradient(circle at 88% 4%, rgba(102, 139, 104, 0.10), transparent 28%), var(--color-bg);
}
.sources-hero { padding: 36px 24px 28px; background: transparent; color: var(--color-text); }
.hero-texture, .hero-grid-overlay { display: none; }
.hero-content, .sources-body { max-width: 1080px; }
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
.sources-body { padding: 14px 24px 72px; }
.filter-bar { gap: 8px; padding: 8px; background: rgba(251, 250, 246, 0.72); border: 1px solid var(--color-border-subtle); border-radius: 16px; }
.filter-chip { min-height: 38px; padding: 8px 14px; border-radius: 10px; }
.filter-chip.active { background: var(--color-primary); color: #fff; box-shadow: none; }
.sources-list { gap: 16px; }
.source-card {
  background: rgba(251, 250, 246, 0.92);
  border: 1px solid var(--color-border-subtle);
  border-radius: 20px;
  box-shadow: none;
}
.source-card:hover { border-color: rgba(102, 139, 104, 0.38); box-shadow: var(--shadow-md); transform: translateY(-2px); }
.card-accent { display: none; }
.card-body { padding: 24px 26px; }
.card-title { font-family: 'Noto Serif SC', 'Songti SC', serif; font-size: 22px; font-weight: 600; }
.type-badge, .meta-chip, .kp-tag { border-radius: 999px; }
.meta-chip, .kp-tag { background: var(--color-surface-muted); border-color: transparent; color: var(--color-text-secondary); }
.detail-panel { background: var(--color-surface-warm); border-color: var(--color-border-subtle); }
.state-card, .empty-state {
  background: rgba(251, 250, 246, 0.76);
  border: 1px solid var(--color-border-subtle);
  border-radius: 24px;
}
@media (max-width: 640px) {
  .sources-hero, .sources-body { padding-left: 16px; padding-right: 16px; }
  .card-body { padding: 20px 18px; }
}
</style>
