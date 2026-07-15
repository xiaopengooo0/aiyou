<template>
  <div class="poi-page">
    <!-- Cinematic Hero -->
    <header class="poi-hero">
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
        <div class="hero-eyebrow">EXPLORE &amp; DISCOVER</div>
        <h1 class="hero-title">沿途探索</h1>
        <p class="hero-subtitle">搜索景点、美食与服务区，发现旅途中的每一处惊喜</p>
        <div class="hero-rule"></div>
      </div>
    </header>

    <div class="poi-body">
      <!-- Search Bar -->
      <div class="search-panel">
        <div class="search-wrapper">
          <div class="search-field">
            <svg class="search-icon" viewBox="0 0 20 20" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round">
              <circle cx="8.5" cy="8.5" r="6"/>
              <line x1="13" y1="13" x2="17.5" y2="17.5"/>
            </svg>
            <input
              v-model="keyword"
              class="search-input"
              type="text"
              placeholder="搜索景点、餐厅、加油站..."
              @keyup.enter="doSearch"
            />
          </div>
          <div class="search-divider"></div>
          <div class="city-field">
            <svg class="city-icon" viewBox="0 0 20 20" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
              <path d="M10 2 L10 8 M10 11 L10 18"/>
              <path d="M6 5 L6 8 M14 5 L14 8"/>
              <path d="M3 8 L17 8"/>
              <path d="M4 18 L16 18"/>
            </svg>
            <input
              v-model="city"
              class="city-input"
              type="text"
              placeholder="城市（可选）"
              @keyup.enter="doSearch"
            />
          </div>
          <button class="search-btn" @click="doSearch" :disabled="loading">
            <span v-if="loading" class="btn-spinner"></span>
            <svg v-else viewBox="0 0 20 20" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
              <circle cx="8.5" cy="8.5" r="6"/>
              <line x1="13" y1="13" x2="17.5" y2="17.5"/>
            </svg>
            {{ loading ? '搜索中' : '探索' }}
          </button>
        </div>
      </div>

      <!-- Results -->
      <div v-if="results.length" class="results-list">
        <div class="results-count">找到 {{ results.length }} 个地点</div>
        <div
          v-for="(poi, idx) in results"
          :key="idx"
          class="poi-card slide-up"
          :style="{ animationDelay: `${idx * 0.06}s` }"
        >
          <div class="card-accent" :style="{ background: typeGradient(poi.type) }"></div>
          <div class="card-body">
            <div class="card-top">
              <div class="poi-type-badge" :style="{ background: typeGhost(poi.type), color: typeColor(poi.type) }">
                <svg viewBox="0 0 16 16" width="12" height="12" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M8 1 L10 6 L8 4.5 L6 6 Z"/>
                  <circle cx="8" cy="10" r="5"/>
                </svg>
                {{ poi.type }}
              </div>
              <span v-if="poi.tel" class="poi-tel">
                <svg viewBox="0 0 16 16" width="11" height="11" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round">
                  <path d="M3.5 1.5 L6 1.5 L7 5 L5.5 6.5 Q7 10 9.5 10.5 L11 9 L14.5 10 L14.5 12.5 Q14.5 14 13 14 Q8 13.5 4.5 10 Q1 6.5 1 3 Q1 1.5 3.5 1.5Z"/>
                </svg>
                {{ poi.tel }}
              </span>
            </div>
            <h3 class="poi-name">{{ poi.name }}</h3>
            <div class="poi-location">
              <svg viewBox="0 0 16 16" width="12" height="12" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round">
                <path d="M8 1 C5 1 3 3.5 3 6 C3 10 8 15 8 15 C8 15 13 10 13 6 C13 3.5 11 1 8 1Z"/>
                <circle cx="8" cy="6" r="2"/>
              </svg>
              <span>{{ poi.address || '地址暂无' }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Error State -->
      <div v-else-if="errorMessage" class="state-card error-state">
        <div class="state-icon-wrap">
          <svg viewBox="0 0 48 48" width="48" height="48" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" opacity="0.6">
            <circle cx="24" cy="24" r="20"/>
            <line x1="24" y1="16" x2="24" y2="28"/>
            <circle cx="24" cy="33" r="1.5" fill="currentColor" stroke="none"/>
          </svg>
        </div>
        <h3 class="state-heading">搜索遇到了问题</h3>
        <p class="state-desc">{{ errorMessage }}</p>
      </div>

      <!-- No Results State -->
      <div v-else-if="searched" class="state-card">
        <div class="state-icon-wrap">
          <svg viewBox="0 0 48 48" width="48" height="48" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" opacity="0.35">
            <circle cx="20" cy="20" r="12"/>
            <line x1="29" y1="29" x2="42" y2="42"/>
            <path d="M15 20 L25 20"/>
          </svg>
        </div>
        <h3 class="state-heading">未找到相关地点</h3>
        <p class="state-desc">试试换个关键词，或缩小搜索范围到具体城市</p>
      </div>

      <!-- Initial Discovery State -->
      <div v-else class="discovery-state">
        <div class="discovery-compass">
          <svg viewBox="0 0 80 80" width="80" height="80" fill="none" stroke="currentColor" stroke-width="1.2">
            <circle cx="40" cy="40" r="36" opacity="0.15"/>
            <circle cx="40" cy="40" r="28" opacity="0.1"/>
            <circle cx="40" cy="40" r="2" fill="currentColor" opacity="0.3"/>
            <line x1="40" y1="8" x2="40" y2="20" opacity="0.2"/>
            <line x1="40" y1="60" x2="40" y2="72" opacity="0.2"/>
            <line x1="8" y1="40" x2="20" y2="40" opacity="0.2"/>
            <line x1="60" y1="40" x2="72" y2="40" opacity="0.2"/>
            <polygon points="40,14 44,40 40,32 36,40" fill="var(--color-accent)" opacity="0.5"/>
            <polygon points="40,66 44,40 40,48 36,40" fill="var(--color-primary)" opacity="0.3"/>
          </svg>
        </div>
        <h3 class="state-heading">探索旅途中的精彩</h3>
        <p class="state-desc">输入关键词，发现沿途的景点、美食与服务区</p>
        <div class="discovery-hints">
          <button class="hint-chip" @click="quickSearch('西湖')">
            <span>景点</span>
          </button>
          <button class="hint-chip" @click="quickSearch('火锅')">
            <span>美食</span>
          </button>
          <button class="hint-chip" @click="quickSearch('加油站')">
            <span>服务区</span>
          </button>
          <button class="hint-chip" @click="quickSearch('酒店')">
            <span>住宿</span>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { isAxiosError } from 'axios'
import { poiApi } from '@/api'

interface POIResult {
  name: string
  type: string
  address: string
  location: string
  lat: string
  lng: string
  tel: string
}

const keyword = ref('')
const city = ref('')
const loading = ref(false)
const searched = ref(false)
const results = ref<POIResult[]>([])
const errorMessage = ref('')

const TYPE_COLORS: Record<string, string> = {
  '风景名胜': '#668b68',
  '公园广场': '#668b68',
  '餐饮服务': '#d97745',
  '住宿服务': '#7c7865',
  '加油站': '#234c5a',
  '汽车服务': '#234c5a',
  '购物服务': '#8a6f62',
  '医疗保健': '#a35f55',
  '科教文化': '#647c77',
  '体育休闲': '#9a814f',
}

function typeColor(type: string): string {
  for (const [key, color] of Object.entries(TYPE_COLORS)) {
    if (type.includes(key)) return color
  }
  return 'var(--color-primary)'
}

function typeGradient(type: string): string {
  const c = typeColor(type)
  return `linear-gradient(180deg, ${c}, ${c}dd)`
}

function typeGhost(type: string): string {
  const c = typeColor(type)
  return `${c}14`
}

function quickSearch(term: string) {
  keyword.value = term
  doSearch()
}

function getSearchErrorMessage(error: unknown) {
  if (isAxiosError(error)) {
    const status = error.response?.status
    const detail = typeof error.response?.data?.detail === 'string'
      ? error.response.data.detail
      : ''

    if (status === 401 || status === 403) {
      return '搜索服务当前仍要求登录。请重启后端服务，或登录后再试。'
    }

    if (status && status >= 500) {
      return '搜索服务暂时不可用，请稍后再试。'
    }

    if (detail) {
      return detail
    }

    if (error.message) {
      return error.message
    }
  }

  return '搜索失败，请检查网络连接后重试。'
}

async function doSearch() {
  const trimmedKeyword = keyword.value.trim()

  if (!trimmedKeyword) {
    searched.value = false
    results.value = []
    errorMessage.value = '请输入关键词后再搜索。'
    return
  }

  loading.value = true
  searched.value = true
  errorMessage.value = ''

  try {
    const params: Parameters<typeof poiApi.search>[0] = { keywords: trimmedKeyword }
    if (city.value.trim()) params.city = city.value.trim()

    const { data } = await poiApi.search(params)
    results.value = data.pois ?? []
  } catch (e) {
    console.error('POI search failed:', e)
    results.value = []
    errorMessage.value = getSearchErrorMessage(e)
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.poi-page {
  min-height: 100vh;
  background: var(--color-bg);
}

/* ════════════════════════════════════════
   HERO — Cinematic Editorial Header
   ════════════════════════════════════════ */
.poi-hero {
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
  font-size: var(--text-xs);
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
.nav-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.1);
  color: rgba(255, 255, 255, 0.7);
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
  font-size: var(--text-3xl);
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
.poi-body {
  max-width: 640px;
  margin: 0 auto;
  padding: 0 16px 48px;
}

/* ════════════════════════════════════════
   SEARCH PANEL
   ════════════════════════════════════════ */
.search-panel {
  padding: 28px 0 8px;
}

.search-wrapper {
  display: flex;
  align-items: center;
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-md);
  border: 1.5px solid var(--color-border);
  overflow: hidden;
  transition: border-color 0.2s, box-shadow 0.2s;
}
.search-wrapper:focus-within {
  border-color: var(--color-primary);
  box-shadow: var(--shadow-md), 0 0 0 3px var(--color-primary-ghost);
}

.search-field,
.city-field {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 4px 0 16px;
}

.search-icon,
.city-icon {
  flex-shrink: 0;
  color: var(--color-text-muted);
  opacity: 0.5;
}
.search-wrapper:focus-within .search-icon {
  color: var(--color-primary);
  opacity: 1;
}

.search-input,
.city-input {
  border: none;
  outline: none;
  background: transparent;
  font-size: var(--text-base);
  color: var(--color-text);
  font-family: inherit;
  padding: 14px 0;
  min-width: 0;
}
.search-input {
  flex: 1;
}
.search-input::placeholder,
.city-input::placeholder {
  color: var(--color-text-muted);
}
.city-input {
  width: 120px;
}

.search-divider {
  width: 1px;
  height: 24px;
  background: var(--color-border);
  flex-shrink: 0;
}

.search-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 10px 20px;
  margin: 6px 6px 6px 8px;
  background: var(--color-primary);
  color: #fff;
  border: none;
  border-radius: var(--radius-sm);
  font-size: var(--text-body);
  font-weight: 600;
  cursor: pointer;
  transition: var(--transition);
  white-space: nowrap;
  font-family: inherit;
}
.search-btn:hover:not(:disabled) {
  background: var(--color-primary-light);
  box-shadow: 0 2px 8px rgba(21, 83, 168, 0.3);
}
.search-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.btn-spinner {
  width: 14px;
  height: 14px;
  border: 2px solid rgba(255, 255, 255, 0.3);
  border-top-color: #fff;
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}

/* ════════════════════════════════════════
   RESULTS
   ════════════════════════════════════════ */
.results-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding-top: 12px;
}

.results-count {
  font-size: var(--text-sm);
  color: var(--color-text-muted);
  font-weight: 500;
  padding-left: 2px;
  margin-bottom: 2px;
}

/* ── POI Card ── */
.poi-card {
  display: flex;
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  overflow: hidden;
  box-shadow: var(--shadow-sm);
  opacity: 0;
  transition: transform 0.2s cubic-bezier(0.4, 0, 0.2, 1), box-shadow 0.2s cubic-bezier(0.4, 0, 0.2, 1);
}
.poi-card:hover {
  transform: translateY(-2px);
  box-shadow: var(--shadow-md);
}

.card-accent {
  width: 4px;
  flex-shrink: 0;
}

.card-body {
  flex: 1;
  padding: 18px 20px 16px;
  min-width: 0;
}

/* ── Card Top: Type Badge + Phone ── */
.card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 10px;
}

.poi-type-badge {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: var(--text-xs);
  font-weight: 600;
  padding: 3px 10px;
  border-radius: 100px;
  letter-spacing: 0.02em;
}

.poi-tel {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* ── Name & Location ── */
.poi-name {
  font-size: var(--text-lg);
  font-weight: 700;
  color: var(--color-text);
  margin: 0 0 8px;
  line-height: var(--leading-tight);
  letter-spacing: -0.01em;
}

.poi-location {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
  line-height: var(--leading-normal);
}
.poi-location svg {
  flex-shrink: 0;
  margin-top: 2px;
  opacity: 0.5;
}

/* ════════════════════════════════════════
   STATES (Error / Empty / Discovery)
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
  margin-bottom: var(--space-md);
  color: var(--color-text-muted);
}
.error-state .state-icon-wrap {
  color: var(--color-accent);
}

.state-heading {
  font-size: var(--text-xl);
  font-weight: 700;
  color: var(--color-text);
  margin: 0 0 8px;
  letter-spacing: -0.01em;
}
.error-state .state-heading {
  color: #9a3412;
}

.state-desc {
  font-size: var(--text-body);
  color: var(--color-text-secondary);
  margin: 0;
  line-height: var(--leading-normal);
  max-width: 320px;
  margin-left: auto;
  margin-right: auto;
}

/* ── Discovery Initial State ── */
.discovery-state {
  text-align: center;
  padding: 56px 24px 48px;
}

.discovery-compass {
  margin-bottom: var(--space-lg);
  color: var(--color-text-muted);
  animation: fadeIn 0.6s ease;
}

.discovery-state .state-heading {
  margin-bottom: 6px;
}

.discovery-state .state-desc {
  margin-bottom: var(--space-xl);
}

.discovery-hints {
  display: flex;
  justify-content: center;
  gap: 10px;
  flex-wrap: wrap;
}

.hint-chip {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  border-radius: 100px;
  border: 1px solid var(--color-border);
  background: var(--color-surface);
  font-size: var(--text-sm);
  font-weight: 500;
  color: var(--color-text-secondary);
  cursor: pointer;
  transition: var(--transition);
  font-family: inherit;
}
.hint-chip:hover {
  border-color: var(--color-primary);
  color: var(--color-primary);
  background: var(--color-primary-ghost);
  transform: translateY(-1px);
  box-shadow: var(--shadow-sm);
}
.hint-emoji {
  font-size: 15px;
}

/* ════════════════════════════════════════
   RESPONSIVE
   ════════════════════════════════════════ */
@media (max-width: 520px) {
  .poi-hero {
    padding: 28px 16px 40px;
  }
  .hero-title {
    font-size: var(--text-2xl);
  }
  .hero-subtitle {
    font-size: var(--text-body);
  }
  .poi-body {
    padding: 0 12px 36px;
  }
  .search-wrapper {
    flex-wrap: wrap;
    border-radius: var(--radius-md);
  }
  .search-field {
    width: 100%;
    padding: 0 16px;
  }
  .search-divider {
    display: none;
  }
  .city-field {
    flex: 1;
    padding: 0 0 0 16px;
  }
  .city-input {
    width: auto;
    flex: 1;
  }
  .search-btn {
    margin: 0 6px 6px;
  }
  .poi-name {
    font-size: var(--text-base);
  }
  .discovery-hints {
    gap: 8px;
  }
  .hint-chip {
    padding: 6px 12px;
    font-size: var(--text-xs);
  }
}

@keyframes spin {
  to { transform: rotate(360deg); }
}
/* ── Brand v1 ── */
.poi-page {
  background: radial-gradient(circle at 88% 4%, rgba(102, 139, 104, 0.10), transparent 28%), var(--color-bg);
}
.poi-hero { padding: 36px 24px 28px; background: transparent; color: var(--color-text); }
.hero-texture, .hero-grid-overlay { display: none; }
.hero-content, .poi-body { max-width: 1080px; }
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
.poi-body { padding: 14px 24px 72px; }
.search-panel {
  background: rgba(251, 250, 246, 0.94);
  border: 1px solid var(--color-border-subtle);
  border-radius: 20px;
  box-shadow: none;
}
.search-wrapper { background: var(--color-surface-warm); border-color: var(--color-border); border-radius: 14px; }
.search-wrapper:focus-within { border-color: rgba(35, 76, 90, 0.55); box-shadow: 0 0 0 3px var(--color-primary-ghost); }
.search-btn { min-height: 44px; background: var(--color-primary); border-radius: 12px; box-shadow: none; }
.search-btn:hover:not(:disabled) { background: var(--color-primary-light); transform: translateY(-1px); box-shadow: none; }
.results-list { gap: 16px; }
.poi-card {
  background: rgba(251, 250, 246, 0.92);
  border: 1px solid var(--color-border-subtle);
  border-radius: 20px;
  box-shadow: none;
}
.poi-card:hover { border-color: rgba(102, 139, 104, 0.38); box-shadow: var(--shadow-md); transform: translateY(-2px); }
.card-accent { display: none; }
.card-body { padding: 24px; }
.poi-name { font-family: 'Noto Serif SC', 'Songti SC', serif; font-size: 22px; font-weight: 600; }
.poi-type-badge { border-radius: 999px; }
.state-card, .discovery-state {
  background: rgba(251, 250, 246, 0.76);
  border: 1px solid var(--color-border-subtle);
  border-radius: 24px;
}
.hint-chip { min-height: 40px; padding: 9px 16px; background: var(--color-surface); border-color: var(--color-border); border-radius: 999px; }
.hint-chip:hover { color: var(--color-primary); border-color: rgba(35, 76, 90, 0.35); background: var(--color-primary-ghost); }
.hint-emoji { display: none; }
@media (max-width: 640px) {
  .poi-hero, .poi-body { padding-left: 16px; padding-right: 16px; }
  .search-wrapper { align-items: stretch; }
}
</style>
