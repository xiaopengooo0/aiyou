<template>
  <div class="profile-page">
    <header class="profile-header">
      <div class="header-inner">
        <button class="back-btn" @click="$router.push('/')">
          <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
            <path d="M19 12H5M12 19l-7-7 7-7"/>
          </svg>
          返回对话
        </button>
        <h1 class="page-title">个人中心</h1>
      </div>
    </header>

    <div class="profile-body">
      <!-- 用户卡片 -->
      <div class="user-card">
        <div class="user-avatar">
          <span>{{ user?.nickname?.[0] || '?' }}</span>
        </div>
        <div class="user-info">
          <h2 class="user-name">{{ user?.nickname || '未设置昵称' }}</h2>
          <p class="user-phone">{{ maskedPhone }}</p>
        </div>
      </div>

      <!-- 旅行数据概览 -->
      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-value">{{ totalTrips }}</div>
          <div class="stat-label">总行程数</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">{{ totalKm }}</div>
          <div class="stat-label">总公里数</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">{{ visitedCities }}</div>
          <div class="stat-label">到访城市</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">{{ vehicles.length }}</div>
          <div class="stat-label">我的车辆</div>
        </div>
      </div>

      <!-- 车辆管理 -->
      <div class="section-card">
        <div class="section-header">
          <h3>车辆管理</h3>
          <button class="add-btn" @click="showVehicleForm = true">+ 添加</button>
        </div>
        <div v-if="vehicles.length === 0" class="empty-state">
          还没有添加车辆，添加后可获得更精准的行程规划
        </div>
        <div v-else class="vehicle-list">
          <div v-for="v in vehicles" :key="v.id" class="vehicle-item">
            <div class="vehicle-icon">
              {{ v.type === 'electric' ? 'EV' : v.type === 'hybrid' ? 'HEV' : 'ICE' }}
            </div>
            <div class="vehicle-info">
              <div class="vehicle-name">{{ v.brand ?? '' }} {{ v.model ?? '未命名车辆' }}</div>
              <div class="vehicle-meta">
                <span class="vehicle-type-badge">{{ typeLabel(v.type ?? '') }}</span>
                <span v-if="v.range_km">续航 {{ v.range_km }}km</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 驾驶偏好 -->
      <div class="section-card">
        <div class="section-header">
          <h3>驾驶偏好</h3>
        </div>
        <div v-if="pref" class="pref-grid">
          <div class="pref-item">
            <span class="pref-label">每日最大里程</span>
            <span class="pref-value">{{ pref.daily_max_distance }} km</span>
          </div>
          <div class="pref-item">
            <span class="pref-label">每日最大驾驶时长</span>
            <span class="pref-value">{{ pref.daily_max_drive_hours }} 小时</span>
          </div>
          <div class="pref-item">
            <span class="pref-label">道路偏好</span>
            <span class="pref-value">{{ roadPrefLabel(pref.road_preference ?? '') }}</span>
          </div>
        </div>
      </div>

      <!-- 退出 -->
      <button class="logout-btn" @click="logout">退出登录</button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { userApi, tripApi } from '@/api'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()
interface UserProfile {
  nickname?: string
  phone?: string
  [key: string]: unknown
}

interface Vehicle {
  id: string
  brand?: string
  model?: string
  type?: string
  range_km?: number
  [key: string]: unknown
}

interface UserPreferences {
  daily_max_distance?: number
  daily_max_drive_hours?: number
  road_preference?: string
  [key: string]: unknown
}

const user = ref<UserProfile | null>(null)
const vehicles = ref<Vehicle[]>([])
const pref = ref<UserPreferences | null>(null)
const showVehicleForm = ref(false)

interface TripItem {
  id: string
  total_distance_km?: number
  origin?: string
  destination?: string
  [key: string]: unknown
}

const trips = ref<TripItem[]>([])

const maskedPhone = computed(() => {
  const phone = (user.value?.phone as string) || ''
  return phone.length === 11 ? phone.slice(0, 3) + '****' + phone.slice(7) : phone
})

const totalTrips = computed(() => trips.value.length)

const totalKm = computed(() => {
  const sum = trips.value.reduce((acc, t) => acc + (t.total_distance_km ?? 0), 0)
  return sum > 0 ? `${Math.round(sum)}` : '0'
})

const visitedCities = computed(() => {
  const cities = new Set<string>()
  for (const t of trips.value) {
    if (t.origin) cities.add(t.origin)
    if (t.destination) cities.add(t.destination)
  }
  return cities.size
})

onMounted(async () => {
  const [userRes, vehicleRes, prefRes, tripRes] = await Promise.all([
    userApi.getMe(),
    userApi.getVehicles(),
    userApi.getPreferences(),
    tripApi.list().catch(() => ({ data: [] })),
  ])
  user.value = userRes.data
  vehicles.value = vehicleRes.data
  pref.value = prefRes.data
  trips.value = (tripRes as { data: TripItem[] }).data ?? []
})

function typeLabel(type: string) {
  const map: Record<string, string> = { oil: '燃油车', electric: '纯电', hybrid: '混动' }
  return map[type] || type
}

function roadPrefLabel(pref: string) {
  const map: Record<string, string> = { highway: '偏好高速', national: '偏好国道', any: '无偏好' }
  return map[pref] || pref
}

function logout() {
  userStore.clearTokens()
  router.push('/login')
}
</script>

<style scoped>
.profile-page {
  min-height: 100vh;
  background: var(--color-bg);
}

.profile-header {
  background: var(--sidebar-bg);
  padding: 16px 24px 20px;
}
.header-inner {
  max-width: 600px;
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
  margin-bottom: 12px;
}
.back-btn:hover { background: rgba(255,255,255,0.2); }
.page-title {
  font-size: 22px;
  font-weight: 700;
  color: #fff;
  margin: 0;
}

.profile-body {
  max-width: 600px;
  margin: 0 auto;
  padding: 24px 16px;
}

/* ── 用户卡片 ── */
.user-card {
  display: flex;
  align-items: center;
  gap: 16px;
  background: var(--color-surface);
  border-radius: 14px;
  padding: 24px;
  box-shadow: var(--shadow-md);
  margin-bottom: 20px;
}
.user-avatar {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  background: var(--color-primary);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  font-weight: 700;
  flex-shrink: 0;
}
.user-name {
  font-size: 18px;
  font-weight: 600;
  margin: 0;
}
.user-phone {
  font-size: 14px;
  color: var(--color-text-secondary);
  margin: 4px 0 0;
}

/* ── 数据概览 ── */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 10px;
  margin-bottom: 20px;
}
.stat-card {
  background: var(--color-surface);
  border-radius: 12px;
  padding: 14px 8px;
  text-align: center;
  box-shadow: var(--shadow-sm);
}
.stat-icon {
  font-size: 22px;
  display: block;
  margin-bottom: 4px;
}
.stat-value {
  font-size: 18px;
  font-weight: 700;
  color: var(--color-text);
}
.stat-label {
  font-size: 11px;
  color: var(--color-text-secondary);
  margin-top: 2px;
}

/* ── 功能区卡片 ── */
.section-card {
  background: var(--color-surface);
  border-radius: 14px;
  padding: 20px;
  margin-bottom: 16px;
  box-shadow: var(--shadow-sm);
}
.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}
.section-header h3 {
  font-size: 16px;
  font-weight: 600;
  margin: 0;
  display: flex;
  align-items: center;
  gap: 6px;
}
.section-icon { font-size: 18px; }
.add-btn {
  padding: 4px 12px;
  border-radius: 6px;
  border: 1px solid var(--color-primary);
  color: var(--color-primary);
  background: none;
  font-size: 13px;
  cursor: pointer;
}
.add-btn:hover {
  background: rgba(26,115,232,0.05);
}

.empty-state {
  padding: 20px;
  text-align: center;
  font-size: 14px;
  color: var(--color-text-secondary);
}

/* ── 车辆列表 ── */
.vehicle-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 0;
  border-bottom: 1px solid var(--color-border);
}
.vehicle-item:last-child { border-bottom: none; }
.vehicle-icon {
  font-size: 24px;
  width: 40px;
  text-align: center;
}
.vehicle-name {
  font-size: 14px;
  font-weight: 500;
}
.vehicle-meta {
  display: flex;
  gap: 8px;
  font-size: 12px;
  color: var(--color-text-secondary);
  margin-top: 2px;
}
.vehicle-type-badge {
  padding: 1px 6px;
  border-radius: 4px;
  background: #f1f5f9;
  font-size: 11px;
}

/* ── 偏好 ── */
.pref-grid {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.pref-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 0;
  border-bottom: 1px solid var(--color-border);
}
.pref-item:last-child { border-bottom: none; }
.pref-label {
  font-size: 14px;
  color: var(--color-text-secondary);
}
.pref-value {
  font-size: 14px;
  font-weight: 500;
}

/* ── 退出 ── */
.logout-btn {
  display: block;
  width: 100%;
  padding: 12px;
  margin-top: 24px;
  border-radius: 10px;
  border: 1px solid #fca5a5;
  background: none;
  color: #dc2626;
  font-size: 14px;
  cursor: pointer;
  transition: var(--transition);
}
.logout-btn:hover {
  background: #fef2f2;
}
/* ── Brand v1 ── */
.profile-page {
  background: radial-gradient(circle at 86% 4%, rgba(102, 139, 104, 0.10), transparent 28%), var(--color-bg);
}
.profile-header { padding: 32px 24px 18px; background: transparent; color: var(--color-text); }
.header-inner, .profile-body { max-width: 960px; }
.back-btn {
  min-height: 38px;
  padding: 8px 13px;
  background: rgba(251, 250, 246, 0.76);
  border: 1px solid var(--color-border);
  border-radius: 12px;
  color: var(--color-text-secondary);
}
.back-btn:hover { background: var(--color-surface); color: var(--color-primary); }
.page-title {
  margin-top: 24px;
  font-size: clamp(34px, 5vw, 48px);
  font-weight: 600;
  letter-spacing: -0.04em;
}
.profile-body { padding: 18px 24px 72px; }
.user-card, .stat-card, .section-card {
  background: rgba(251, 250, 246, 0.92);
  border: 1px solid var(--color-border-subtle);
  box-shadow: none;
}
.user-card { padding: 28px; border-radius: 24px; }
.user-avatar { background: var(--color-primary); box-shadow: none; }
.user-name {
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  color: var(--color-text);
  font-size: 24px;
}
.stats-grid { gap: 14px; }
.stat-card { min-height: 126px; padding: 24px 18px; border-radius: 18px; }
.stat-value { color: var(--color-primary); font-size: 30px; font-variant-numeric: tabular-nums; }
.section-card { padding: 24px; border-radius: 20px; }
.section-header h3 {
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 19px;
  color: var(--color-text);
}
.add-btn { min-height: 38px; padding: 8px 14px; background: var(--color-primary-ghost); border-radius: 11px; color: var(--color-primary); }
.add-btn:hover { background: var(--color-primary); color: #fff; }
.vehicle-icon {
  width: 46px;
  height: 46px;
  background: var(--color-secondary-ghost);
  color: var(--color-secondary);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.03em;
}
.vehicle-type-badge { background: var(--color-primary-ghost); color: var(--color-primary); }
.logout-btn {
  min-height: 44px;
  border-radius: 12px;
  border-color: rgba(163, 95, 85, 0.24);
  background: transparent;
  color: #8b554d;
}
.logout-btn:hover { background: rgba(163, 95, 85, 0.08); }
@media (max-width: 640px) {
  .stats-grid { grid-template-columns: repeat(2, 1fr); }
  .profile-header, .profile-body { padding-left: 16px; padding-right: 16px; }
}
</style>
