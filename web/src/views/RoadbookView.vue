<template>
  <div class="roadbook-page">
    <!-- 顶部 -->
    <header class="roadbook-hero">
      <div class="hero-decor"></div>
      <div class="hero-inner">
        <button class="back-btn" @click="$router.back()">
          <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
            <path d="M19 12H5M12 19l-7-7 7-7"/>
          </svg>
          返回行程
        </button>
        <div class="hero-title-group">
          <img class="hero-icon" src="/brand/aiyou-mark.png" alt="" />
          <div>
            <h1>旅途路书</h1>
            <p class="hero-sub">每一段路程都值得被记录</p>
          </div>
        </div>
        <div class="style-badge" v-if="roadbook">
          {{ styleLabel(roadbook.style) }}
        </div>
      </div>
    </header>

    <!-- 路书段落 -->
    <div class="roadbook-body" v-if="roadbook">
      <div class="segments-toc" v-if="roadbook.segments.length > 3">
        <h4>目录</h4>
        <div
          v-for="(seg, idx) in roadbook.segments"
          :key="seg.id"
          class="toc-item"
          @click="scrollToSegment(idx)"
        >
          <span class="toc-num">{{ idx + 1 }}</span>
          {{ seg.title }}
        </div>
      </div>

      <div
        v-for="(seg, idx) in roadbook.segments"
        :key="seg.id"
        class="segment-card slide-up"
        :ref="el => { if (el) segmentRefs[idx] = el as HTMLElement }"
        :style="{ animationDelay: `${idx * 0.08}s` }"
      >
        <div class="segment-header">
          <span class="segment-num">第{{ idx + 1 }}段</span>
          <h3 class="segment-title">{{ seg.title }}</h3>
        </div>

        <div class="segment-content" v-if="seg.content">
          <p v-for="(para, pi) in seg.content.split('\n')" :key="pi">{{ para }}</p>
        </div>

        <div class="segment-tips" v-if="seg.tips">
          <div class="tips-header">
            <span class="tips-label">旅行提示</span>
          </div>
          <p>{{ seg.tips }}</p>
        </div>
      </div>
    </div>

    <div v-else class="loading-state">
      <div class="loading-spinner"></div>
      <p>正在加载路书...</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { roadbookApi } from '@/api'
import type { Roadbook } from '@/types'

const route = useRoute()
const roadbook = ref<Roadbook | null>(null)
const segmentRefs: Record<number, HTMLElement> = reactive({})

onMounted(async () => {
  const { data } = await roadbookApi.get(route.params.id as string)
  roadbook.value = data
})

function styleLabel(style: string) {
  const map: Record<string, string> = { practical: '实用型', literary: '文艺型', fun: '趣味型' }
  return map[style] || style
}

function scrollToSegment(idx: number) {
  const target = segmentRefs[idx]
  if (!target) return
  const top = target.getBoundingClientRect().top + window.scrollY - 24
  window.scrollTo({ top: Math.max(0, top), behavior: 'smooth' })
}
</script>

<style scoped>
.roadbook-page {
  min-height: 100vh;
  background: #faf7f2;
}

/* ── 顶部 ── */
.roadbook-hero {
  position: relative;
  background: linear-gradient(135deg, #292524 0%, #44403c 100%);
  color: #fff;
  padding: 28px 32px 32px;
  overflow: hidden;
}
.hero-decor {
  position: absolute;
  inset: 0;
  background:
    radial-gradient(circle at 10% 90%, rgba(255,107,53,0.15) 0%, transparent 40%),
    radial-gradient(circle at 90% 10%, rgba(74,154,245,0.1) 0%, transparent 40%);
  pointer-events: none;
}
.hero-inner {
  position: relative;
  max-width: 720px;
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
}
.back-btn:hover { background: rgba(255,255,255,0.2); }

.hero-title-group {
  display: flex;
  align-items: center;
  gap: 16px;
}
.hero-icon {
  font-size: 40px;
}
.hero-title-group h1 {
  font-size: 26px;
  font-weight: 700;
  margin: 0;
}
.hero-sub {
  font-size: 14px;
  color: rgba(255,255,255,0.6);
  margin: 4px 0 0;
}
.style-badge {
  display: inline-block;
  margin-top: 12px;
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 12px;
  background: rgba(255,255,255,0.1);
  color: rgba(255,255,255,0.7);
}

/* ── 目录 ── */
.roadbook-body {
  max-width: 720px;
  margin: 0 auto;
  padding: 32px 24px;
}
.segments-toc {
  background: #fff;
  border-radius: 12px;
  padding: 20px;
  margin-bottom: 24px;
  box-shadow: var(--shadow-sm);
}
.segments-toc h4 {
  font-size: 14px;
  color: var(--color-text-secondary);
  margin: 0 0 12px;
  letter-spacing: 1px;
}
.toc-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 0;
  font-size: 14px;
  color: var(--color-text);
  cursor: pointer;
  border-bottom: 1px solid #f5f0eb;
  transition: var(--transition);
}
.toc-item:last-child { border-bottom: none; }
.toc-item:hover { color: var(--color-primary); }
.toc-num {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: #f5f0eb;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
  color: var(--color-text-secondary);
  flex-shrink: 0;
}

/* ── 段落卡片 ── */
.segment-card {
  background: #fff;
  border-radius: 12px;
  padding: 24px;
  margin-bottom: 16px;
  box-shadow: var(--shadow-sm);
  border-left: 3px solid var(--color-primary);
}
.segment-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 16px;
}
.segment-num {
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 1px;
  color: var(--color-primary);
  background: rgba(26,115,232,0.08);
  padding: 2px 8px;
  border-radius: 4px;
}
.segment-title {
  font-size: 18px;
  font-weight: 600;
  color: var(--color-text);
  margin: 0;
}

.segment-content p {
  font-size: 15px;
  line-height: 1.8;
  color: #44403c;
  margin: 0 0 12px;
}

.segment-tips {
  margin-top: 16px;
  padding: 14px 16px;
  background: #fffbeb;
  border-radius: 10px;
  border: 1px solid #fef3c7;
}
.tips-header {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 6px;
}
.tips-icon { font-size: 16px; }
.tips-label {
  font-size: 13px;
  font-weight: 600;
  color: #92400e;
}
.segment-tips p {
  font-size: 14px;
  color: #78350f;
  line-height: 1.6;
  margin: 0;
}

/* ── 加载 ── */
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
  border: 3px solid #e2e8f0;
  border-top-color: var(--color-primary);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  margin-bottom: 12px;
}
@keyframes spin {
  to { transform: rotate(360deg); }
}
/* ── Brand v1 ── */
.roadbook-page {
  background: radial-gradient(circle at 88% 8%, rgba(102, 139, 104, 0.09), transparent 26%), var(--color-bg);
}
.roadbook-hero { padding: 36px 24px 48px; background: var(--color-primary); }
.hero-decor { display: none; }
.hero-inner, .roadbook-body { max-width: 980px; }
.back-btn {
  min-height: 38px;
  padding: 8px 13px;
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.13);
  border-radius: 12px;
}
.hero-title-group { margin-top: 34px; }
.hero-icon { width: 68px; height: 68px; object-fit: cover; border-radius: 18px; }
.hero-title-group h1 { font-size: clamp(36px, 6vw, 54px); font-weight: 600; letter-spacing: -0.04em; }
.hero-sub { color: rgba(255, 255, 255, 0.66); }
.style-badge { background: rgba(255, 255, 255, 0.10); border-color: rgba(255, 255, 255, 0.16); border-radius: 999px; }
.roadbook-body { padding: 34px 24px 72px; }
.segments-toc, .segment-card {
  background: rgba(251, 250, 246, 0.92);
  border: 1px solid var(--color-border-subtle);
  box-shadow: none;
}
.segments-toc { border-radius: 18px; }
.segment-card { padding: 30px; border-radius: 22px; }
.segment-card:hover { border-color: rgba(102, 139, 104, 0.34); box-shadow: var(--shadow-md); }
.segment-num { color: var(--color-secondary); background: var(--color-secondary-ghost); }
.segment-title {
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 24px;
  color: var(--color-text);
}
.segment-content p { font-size: 16px; line-height: 1.9; }
.segment-tips { background: rgba(217, 119, 69, 0.07); border-color: rgba(217, 119, 69, 0.15); border-radius: 14px; }
.tips-label { color: #9a5b38; }
</style>
