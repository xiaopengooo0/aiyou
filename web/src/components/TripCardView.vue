<template>
  <section class="trip-overview-card">
    <header class="overview-header">
      <div class="overview-kicker">AI 行程总览</div>
      <div class="overview-route">
        <span class="route-point origin"></span>
        <strong>{{ card.origin || '出发地' }}</strong>
        <span class="route-line"><i></i></span>
        <strong>{{ card.destination || '目的地' }}</strong>
        <span class="route-point destination"></span>
      </div>
      <h3>{{ card.trip_name || '自驾行程方案' }}</h3>
      <p>已将路线、每日安排与住宿信息整理为可直接浏览的行程方案。</p>
    </header>

    <div class="overview-metrics">
      <div class="metric-item">
        <span>行程天数</span>
        <strong>{{ totalDays }}<small>天</small></strong>
      </div>
      <div class="metric-item">
        <span>预计里程</span>
        <strong>{{ totalDistance || '—' }}<small v-if="totalDistance">km</small></strong>
      </div>
      <div class="metric-item">
        <span>驾驶时长</span>
        <strong>{{ totalDurationLabel }}</strong>
      </div>
      <div class="metric-item">
        <span>沿途推荐</span>
        <strong>{{ scenicSpotCount }}<small>处</small></strong>
      </div>
    </div>

    <div v-if="days.length" class="itinerary-list">
      <article v-for="day in visibleDays" :key="day.day" class="itinerary-day">
        <div class="day-index">
          <span>DAY</span>
          <strong>{{ String(day.day).padStart(2, '0') }}</strong>
        </div>
        <div class="day-content">
          <div class="day-heading">
            <div>
              <h4>{{ day.title || `第 ${day.day} 天` }}</h4>
              <p v-if="day.description">{{ day.description }}</p>
            </div>
            <span v-if="dayDistance(day)" class="day-distance">{{ dayDistance(day) }} km</span>
          </div>

          <div v-if="day.drive_segments?.length" class="segment-list">
            <div v-for="(segment, index) in day.drive_segments" :key="`${day.day}-${index}`" class="segment-row">
              <span class="segment-node"></span>
              <div class="segment-main">
                <strong>{{ segment.origin }} → {{ segment.destination }}</strong>
                <span v-if="segment.distance || segment.duration">
                  <template v-if="segment.distance">{{ segment.distance }} km</template>
                  <template v-if="segment.distance && segment.duration"> · </template>
                  <template v-if="segment.duration">{{ formatDuration(segment.duration) }}</template>
                </span>
                <div v-if="segment.scenic_spots?.length" class="spot-list">
                  <span v-for="spot in segment.scenic_spots" :key="spot">{{ spot }}</span>
                </div>
              </div>
            </div>
          </div>

          <div v-if="day.accommodation?.location" class="stay-row">
            <span class="stay-label">夜宿</span>
            <span>{{ day.accommodation.location }}</span>
            <small v-if="day.accommodation.description">{{ day.accommodation.description }}</small>
          </div>
        </div>
      </article>
    </div>

    <section v-if="hasPlanningBasis" class="planning-basis">
      <div class="basis-heading">
        <div>
          <span>规划依据</span>
          <strong>采集攻略与地图校验已合并</strong>
        </div>
        <button type="button" @click="basisExpanded = !basisExpanded">
          {{ basisExpanded ? '收起' : '查看依据' }}
        </button>
      </div>
      <div v-if="basisExpanded" class="basis-content">
        <div v-if="evidenceSources.length" class="basis-group">
          <span class="basis-label">采用的采集内容</span>
          <a
            v-for="source in evidenceSources"
            :key="source.url"
            :href="source.url"
            target="_blank"
            rel="noopener noreferrer"
            class="evidence-source"
          >
            <strong>{{ source.title }}</strong>
            <small>{{ source.used_for }}</small>
          </a>
        </div>
        <div v-if="selectedCandidates.length" class="basis-group">
          <span class="basis-label">入选候选</span>
          <div class="candidate-list">
            <span v-for="candidate in selectedCandidates" :key="candidate.name">
              {{ candidate.name }}<small v-if="candidate.region"> · {{ candidate.region }}</small>
            </span>
          </div>
        </div>
        <div v-if="limitations.length" class="basis-limitations">
          <strong>数据与执行提醒</strong>
          <span v-for="item in limitations" :key="item">{{ item }}</span>
        </div>
      </div>
    </section>

    <div v-if="card._validation && !card._validation.valid" class="validation-message error">
      <strong>行程草稿校验未通过</strong>
      <span>{{ card._validation.errors.join('；') }}</span>
    </div>
    <div v-else-if="card._validation?.warnings.length" class="validation-message warning">
      <strong>确认前请注意</strong>
      <span>{{ card._validation.warnings.join('；') }}</span>
    </div>
    <div v-if="confirmError" class="validation-message error">{{ confirmError }}</div>

    <footer class="overview-actions">
      <button v-if="days.length > collapsedDayCount" class="secondary-action" type="button" @click="expanded = !expanded">
        {{ expanded ? '收起每日安排' : `展开全部 ${days.length} 天` }}
      </button>
      <button v-if="tripId" class="primary-action" type="button" @click="openTripDetail">
        查看完整行程
        <span>→</span>
      </button>
      <button
        v-else-if="draftId"
        class="primary-action"
        type="button"
        :disabled="confirming || card._validation?.valid === false"
        @click="confirmDraft"
      >
        {{ confirming ? '正在创建...' : '确认并创建行程' }}
        <span>→</span>
      </button>
    </footer>
  </section>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import type { TripCard } from '@/types'
import { chatApi } from '@/api'

const props = defineProps<{ card: TripCard }>()
const router = useRouter()
const expanded = ref(false)
const basisExpanded = ref(false)
const confirming = ref(false)
const confirmError = ref('')
const confirmedTripId = ref<string | null>(null)
const collapsedDayCount = 3

const days = computed(() => props.card.itinerary || [])
const visibleDays = computed(() => expanded.value ? days.value : days.value.slice(0, collapsedDayCount))
const totalDays = computed(() => props.card.total_days || days.value.length || '—')
const tripId = computed(() => confirmedTripId.value || props.card._trip_id || props.card.trip_id)
const draftId = computed(() => props.card._draft_id)
const planningBasis = computed(() => props.card.planning_basis)
const evidenceSources = computed(() => (planningBasis.value?.evidence_sources || []).filter(
  source => /^https?:\/\//i.test(source.url),
))
const selectedCandidates = computed(() => (
  planningBasis.value?.candidate_pois || []
).filter(candidate => candidate.selected))
const limitations = computed(() => planningBasis.value?.limitations || [])
const hasPlanningBasis = computed(() => Boolean(
  evidenceSources.value.length || selectedCandidates.value.length || limitations.value.length,
))
const segments = computed(() => days.value.flatMap(day => day.drive_segments || []))
const totalDistance = computed(() => {
  const sum = segments.value.reduce((total, segment) => total + (Number(segment.distance) || 0), 0)
  return sum > 0 ? Math.round(sum) : 0
})
const totalDuration = computed(() => segments.value.reduce(
  (total, segment) => total + (Number(segment.duration) || 0),
  0,
))
const totalDurationLabel = computed(() => totalDuration.value ? formatDuration(totalDuration.value) : '—')
const scenicSpotCount = computed(() => new Set(
  segments.value.flatMap(segment => segment.scenic_spots || []),
).size)

function dayDistance(day: NonNullable<TripCard['itinerary']>[number]): number {
  return Math.round((day.drive_segments || []).reduce(
    (total, segment) => total + (Number(segment.distance) || 0),
    0,
  ))
}

function formatDuration(minutes: number): string {
  const safeMinutes = Math.round(Number(minutes) || 0)
  const hours = Math.floor(safeMinutes / 60)
  const remainingMinutes = safeMinutes % 60
  if (!hours) return `${remainingMinutes} 分钟`
  if (!remainingMinutes) return `${hours} 小时`
  return `${hours} 小时 ${remainingMinutes} 分`
}

function openTripDetail() {
  if (tripId.value) void router.push(`/trip/${tripId.value}`)
}

async function confirmDraft() {
  if (!draftId.value || confirming.value) return
  confirming.value = true
  confirmError.value = ''
  try {
    const { data } = await chatApi.confirmTripDraft(draftId.value)
    confirmedTripId.value = data.trip_id
    await router.push(`/trip/${data.trip_id}`)
  } catch (error: unknown) {
    confirmError.value = error instanceof Error ? error.message : '行程创建失败，请稍后重试'
  } finally {
    confirming.value = false
  }
}
</script>

<style scoped>
.trip-overview-card {
  width: min(100%, 760px);
  overflow: hidden;
  border: 1px solid var(--color-border-subtle);
  border-radius: 22px;
  background: var(--color-surface);
  box-shadow: 0 18px 48px rgba(24, 34, 28, 0.07);
  animation: overview-in 0.36s ease;
}
.overview-header {
  position: relative;
  padding: 24px 26px 21px;
  overflow: hidden;
  background:
    radial-gradient(circle at 92% 5%, rgba(169, 198, 169, 0.2), transparent 32%),
    var(--color-primary);
  color: #fff;
}
.overview-kicker {
  margin-bottom: 13px;
  color: rgba(255, 255, 255, 0.55);
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.14em;
}
.overview-route {
  display: flex;
  max-width: 560px;
  align-items: center;
  gap: 9px;
  color: rgba(255, 255, 255, 0.92);
  font-size: 13px;
}
.overview-route strong { flex: 0 0 auto; font-weight: 600; }
.route-point { width: 8px; height: 8px; flex: 0 0 8px; border: 2px solid #fff; border-radius: 50%; }
.route-point.destination { background: #d9b08c; border-color: #d9b08c; }
.route-line { position: relative; height: 1px; flex: 1; overflow: visible; background: rgba(255, 255, 255, 0.24); }
.route-line i { position: absolute; top: -2px; left: 32%; width: 5px; height: 5px; border-radius: 50%; background: #a9c6a9; }
.overview-header h3 {
  margin: 16px 0 5px;
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: clamp(21px, 3vw, 28px);
  font-weight: 600;
  letter-spacing: -0.02em;
}
.overview-header p { margin: 0; color: rgba(255, 255, 255, 0.58); font-size: 11.5px; line-height: 1.6; }
.overview-metrics {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  border-bottom: 1px solid var(--color-border-subtle);
  background: var(--color-surface-warm);
}
.metric-item { display: flex; min-width: 0; flex-direction: column; gap: 3px; padding: 14px 18px; border-right: 1px solid var(--color-border-subtle); }
.metric-item:last-child { border-right: 0; }
.metric-item > span { color: var(--color-text-muted); font-size: 10px; }
.metric-item strong { overflow: hidden; color: var(--color-text); font-size: 17px; font-weight: 650; text-overflow: ellipsis; white-space: nowrap; }
.metric-item small { margin-left: 3px; color: var(--color-text-muted); font-size: 9px; font-weight: 500; }
.itinerary-list { padding: 8px 22px 2px; }
.itinerary-day { display: grid; grid-template-columns: 54px minmax(0, 1fr); gap: 13px; padding: 17px 0; border-bottom: 1px solid var(--color-border-subtle); }
.itinerary-day:last-child { border-bottom: 0; }
.day-index { display: flex; height: 48px; flex-direction: column; align-items: center; justify-content: center; border-radius: 14px; background: var(--color-secondary-ghost); color: var(--color-secondary); }
.day-index span { font-size: 8px; font-weight: 700; letter-spacing: 0.12em; }
.day-index strong { font-size: 17px; line-height: 1.1; }
.day-content { min-width: 0; }
.day-heading { display: flex; gap: 12px; align-items: flex-start; justify-content: space-between; }
.day-heading h4 { margin: 1px 0 4px; color: var(--color-text); font-size: 14px; font-weight: 650; }
.day-heading p { margin: 0 0 10px; color: var(--color-text-secondary); font-size: 11.5px; line-height: 1.55; }
.day-distance { flex: 0 0 auto; padding: 3px 8px; border-radius: 999px; background: var(--color-surface-muted); color: var(--color-text-muted); font-size: 9.5px; }
.segment-list { display: flex; flex-direction: column; gap: 8px; }
.segment-row { position: relative; display: flex; gap: 9px; }
.segment-node { width: 7px; height: 7px; flex: 0 0 7px; margin-top: 5px; border: 2px solid var(--color-secondary); border-radius: 50%; background: var(--color-surface); }
.segment-main { display: flex; min-width: 0; flex: 1; flex-direction: column; gap: 2px; }
.segment-main strong { color: var(--color-text); font-size: 11.5px; font-weight: 600; }
.segment-main > span { color: var(--color-text-muted); font-size: 10px; }
.spot-list { display: flex; flex-wrap: wrap; gap: 5px; margin-top: 3px; }
.spot-list span { padding: 3px 7px; border-radius: 999px; background: rgba(217, 119, 69, 0.09); color: #9c5c3d; font-size: 9.5px; }
.stay-row { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin-top: 10px; padding: 8px 10px; border-radius: 11px; background: var(--color-surface-muted); color: var(--color-text-secondary); font-size: 10.5px; }
.stay-row small { width: 100%; padding-left: 35px; color: var(--color-text-muted); }
.stay-label { padding: 2px 6px; border-radius: 6px; background: var(--color-secondary-ghost); color: var(--color-secondary); font-size: 9px; font-weight: 700; }
.planning-basis { margin: 4px 22px 8px; border: 1px solid var(--color-border-subtle); border-radius: 14px; background: var(--color-surface-warm); }
.basis-heading { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 12px 14px; }
.basis-heading > div { display: grid; gap: 2px; }
.basis-heading span, .basis-label { color: var(--color-text-muted); font-size: 9.5px; }
.basis-heading strong { color: var(--color-text); font-size: 12px; }
.basis-heading button { border: 0; background: transparent; color: var(--color-secondary); font: inherit; font-size: 10.5px; cursor: pointer; }
.basis-content { display: grid; gap: 12px; padding: 0 14px 14px; border-top: 1px solid var(--color-border-subtle); }
.basis-group { display: grid; gap: 7px; padding-top: 11px; }
.evidence-source { display: grid; gap: 2px; padding: 8px 10px; border-radius: 9px; background: var(--color-surface); color: inherit; text-decoration: none; }
.evidence-source strong { color: var(--color-text); font-size: 10.5px; }
.evidence-source small { color: var(--color-text-muted); font-size: 9.5px; }
.candidate-list { display: flex; flex-wrap: wrap; gap: 6px; }
.candidate-list > span { padding: 4px 8px; border-radius: 999px; background: var(--color-secondary-ghost); color: var(--color-secondary); font-size: 9.5px; }
.candidate-list small { color: inherit; font-size: 8.5px; opacity: 0.75; }
.basis-limitations { display: grid; gap: 4px; padding: 9px 10px; border-radius: 9px; background: rgba(185, 132, 40, 0.1); color: #77520f; font-size: 9.5px; }
.basis-limitations strong { font-size: 10px; }
.overview-actions { display: flex; justify-content: flex-end; gap: 9px; padding: 14px 22px 18px; }
.overview-actions button { min-height: 37px; padding: 8px 14px; border-radius: 11px; font: inherit; font-size: 11.5px; font-weight: 600; cursor: pointer; }
.overview-actions button:disabled { cursor: not-allowed; opacity: 0.55; }
.validation-message { display: grid; gap: 4px; margin: 14px 24px 0; padding: 11px 13px; border-radius: 10px; font-size: 12px; }
.validation-message.error { background: rgba(180, 68, 58, 0.08); color: #8f3029; }
.validation-message.warning { background: rgba(185, 132, 40, 0.1); color: #77520f; }
.secondary-action { border: 1px solid var(--color-border); background: var(--color-surface); color: var(--color-text-secondary); }
.primary-action { display: flex; align-items: center; gap: 12px; border: 1px solid var(--color-primary); background: var(--color-primary); color: #fff; }
.primary-action:hover { background: var(--color-primary-light); }
@keyframes overview-in { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }

@media (max-width: 640px) {
  .trip-overview-card { border-radius: 17px; }
  .overview-header { padding: 20px 18px; }
  .overview-route { font-size: 11px; }
  .overview-metrics { grid-template-columns: repeat(2, 1fr); }
  .metric-item:nth-child(2) { border-right: 0; }
  .metric-item:nth-child(-n + 2) { border-bottom: 1px solid var(--color-border-subtle); }
  .itinerary-list { padding-inline: 15px; }
  .itinerary-day { grid-template-columns: 43px minmax(0, 1fr); gap: 10px; }
  .day-index { height: 42px; border-radius: 11px; }
  .overview-actions { flex-direction: column; padding-inline: 15px; }
  .overview-actions button { justify-content: center; width: 100%; }
}
</style>
