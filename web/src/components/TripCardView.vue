<template>
  <div class="trip-card">
    <!-- 头部 -->
    <div class="card-header">
      <div class="card-route">
        <span class="route-origin">{{ card.origin || '出发地' }}</span>
        <span class="route-arrow">
          <svg viewBox="0 0 24 8" width="32" height="8"><line x1="0" y1="4" x2="20" y2="4" stroke="#94a3b8" stroke-width="1.5"/><polygon points="20,1 24,4 20,7" fill="#94a3b8"/></svg>
        </span>
        <span class="route-dest">{{ card.destination || '目的地' }}</span>
      </div>
      <div class="card-title">{{ card.trip_name || '自驾行程' }}</div>
    </div>

    <!-- 摘要标签 -->
    <div class="card-tags">
      <span class="tag">{{ card.total_days || '?' }} 天</span>
      <span class="tag" v-if="card.vehicle_type">{{ card.vehicle_type }}</span>
      <span class="tag" v-if="card.daily_route_limit">日限 {{ card.daily_route_limit }} km</span>
    </div>

    <!-- 每日行程 -->
    <div class="card-days" v-if="card.itinerary?.length">
      <div
        v-for="day in card.itinerary"
        :key="day.day"
        class="day-row"
      >
        <div class="day-marker">
          <div class="day-badge">D{{ day.day }}</div>
          <div class="day-line" v-if="day.day < (card.total_days || card.itinerary.length)"></div>
        </div>
        <div class="day-body">
          <div class="day-title">{{ day.title || `第${day.day}天` }}</div>
          <p class="day-desc" v-if="day.description">{{ day.description }}</p>

          <!-- 路段 -->
          <div class="day-segments" v-if="day.drive_segments?.length">
            <div v-for="(seg, i) in day.drive_segments" :key="i" class="seg">
              <span class="seg-route">{{ seg.origin }} → {{ seg.destination }}</span>
              <span class="seg-meta" v-if="seg.distance || seg.duration">
                <span v-if="seg.distance">{{ seg.distance }}km</span>
                <span v-if="seg.duration">{{ formatDuration(seg.duration) }}</span>
              </span>
              <div class="seg-spots" v-if="seg.scenic_spots?.length">
                <span v-for="spot in seg.scenic_spots" :key="spot" class="spot-chip">{{ spot }}</span>
              </div>
            </div>
          </div>

          <!-- 住宿 -->
          <div class="day-stay" v-if="day.accommodation?.location">
            <span class="stay-icon">住宿</span>
            <span>{{ day.accommodation.location }}<span v-if="day.accommodation.description"> — {{ day.accommodation.description }}</span></span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { TripCard } from '@/types'

defineProps<{ card: TripCard }>()

function formatDuration(minutes: number): string {
  const h = Math.floor(minutes / 60)
  const m = minutes % 60
  if (h === 0) return `${m}分钟`
  if (m === 0) return `${h}小时`
  return `${h}小时${m}分`
}
</script>

<style scoped>
.trip-card {
  border-radius: 14px;
  border: 1px solid #e2e8f0;
  background: #fff;
  overflow: hidden;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
  animation: cardSlide 0.4s ease;
}

/* ── 头部 ── */
.card-header {
  background: linear-gradient(135deg, #0f172a 0%, #1e3a5f 100%);
  padding: 16px 20px;
  color: #fff;
}
.card-route {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 600;
  margin-bottom: 4px;
}
.route-origin, .route-dest {
  color: #fff;
}
.route-arrow svg {
  flex-shrink: 0;
}
.card-title {
  font-size: 13px;
  color: rgba(255, 255, 255, 0.7);
}

/* ── 标签 ── */
.card-tags {
  display: flex;
  gap: 8px;
  padding: 10px 20px;
  background: #f8fafc;
  border-bottom: 1px solid #e2e8f0;
}
.tag {
  font-size: 12px;
  padding: 3px 10px;
  border-radius: 12px;
  background: #fff;
  border: 1px solid #e2e8f0;
  color: #475569;
}

/* ── 每日行程 ── */
.card-days {
  padding: 16px 20px;
}
.day-row {
  display: flex;
  gap: 14px;
  margin-bottom: 12px;
}
.day-row:last-child { margin-bottom: 0; }

.day-marker {
  display: flex;
  flex-direction: column;
  align-items: center;
  width: 36px;
  flex-shrink: 0;
}
.day-badge {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: var(--color-primary);
  color: #fff;
  font-size: 11px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.day-line {
  width: 2px;
  flex: 1;
  min-height: 8px;
  background: linear-gradient(180deg, #cbd5e1, transparent);
  margin-top: 4px;
}

.day-body {
  flex: 1;
  min-width: 0;
}
.day-title {
  font-size: 14px;
  font-weight: 600;
  color: #1e293b;
  margin-bottom: 4px;
}
.day-desc {
  font-size: 13px;
  color: #64748b;
  line-height: 1.6;
  margin: 0 0 8px;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

/* ── 路段 ── */
.day-segments {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 8px;
}
.seg {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 6px;
  font-size: 12px;
}
.seg-route {
  color: #334155;
  font-weight: 500;
}
.seg-meta {
  color: #94a3b8;
}
.seg-meta span + span::before {
  content: ' · ';
}
.seg-spots {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  width: 100%;
}
.spot-chip {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 10px;
  background: #fff7ed;
  color: #9a3412;
  border: 1px solid #fed7aa;
}

/* ── 住宿 ── */
.day-stay {
  display: flex;
  align-items: baseline;
  gap: 4px;
  font-size: 12px;
  color: #64748b;
}
.stay-icon {
  flex-shrink: 0;
}

@keyframes cardSlide {
  from { opacity: 0; transform: translateY(10px); }
  to   { opacity: 1; transform: translateY(0); }
}
/* ── Brand v1 ── */
.trip-card {
  background: var(--color-surface);
  border-color: var(--color-border-subtle);
  border-radius: 18px;
  box-shadow: none;
}
.card-header { background: var(--color-primary); }
.card-title { font-family: 'Noto Serif SC', 'Songti SC', serif; }
.tag, .spot-chip { background: var(--color-surface-muted); color: var(--color-text-secondary); border-color: transparent; border-radius: 999px; }
.day-badge { background: var(--color-secondary); box-shadow: none; }
.day-line { background: var(--color-border); }
.day-stay { background: var(--color-secondary-ghost); border-color: rgba(102, 139, 104, 0.16); border-radius: 12px; }
.stay-icon { font-size: 11px; font-weight: 700; color: var(--color-secondary); }
</style>
