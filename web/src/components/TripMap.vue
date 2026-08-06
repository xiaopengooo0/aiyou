<template>
  <div class="trip-map-wrapper">
    <div class="map-meta">
      <div class="map-meta-item">
        <span class="meta-label">起点</span>
        <span class="meta-value">{{ originName || '未提供' }}</span>
      </div>
      <div class="map-meta-item">
        <span class="meta-label">终点</span>
        <span class="meta-value">{{ destinationName || '未提供' }}</span>
      </div>
      <div class="map-meta-item">
        <span class="meta-label">路段</span>
        <span class="meta-value">{{ segments.length }} 段</span>
      </div>
      <div class="map-meta-item">
        <span class="meta-label">POI</span>
        <span class="meta-value">{{ pois.length }} 个</span>
      </div>
    </div>
    <div v-if="displayedMapError" class="map-placeholder">
      <img class="placeholder-icon" src="/brand/aiyou-mark.png" alt="" />
      <span>地图加载失败：{{ displayedMapError }}</span>
      <button class="map-retry-button" type="button" @click="initializeMap">重新加载</button>
    </div>
    <div v-else-if="!hasCoordinates" class="map-placeholder">
      <img class="placeholder-icon" src="/brand/aiyou-mark.png" alt="" />
      <span>暂无坐标数据，服务端会在打开详情时自动补全</span>
    </div>
    <div v-show="!displayedMapError && hasCoordinates" class="map-viewport">
      <div ref="mapContainer" class="map-container"></div>

      <!-- Day-color legend -->
      <div v-if="dayCount > 0" class="map-legend">
        <div class="legend-title">日程</div>
        <div
          v-for="d in dayCount"
          :key="d"
          class="legend-item"
          :class="{ 'legend-item-active': activeDay === d }"
          @click="highlightSegmentByDay(d)"
        >
          <span class="legend-swatch" :style="{ background: dayColor(d) }"></span>
          <span class="legend-label">D{{ d }}</span>
        </div>
      </div>

      <!-- Active segment info panel -->
      <Transition name="panel-slide">
        <div v-if="activeSegment" class="segment-panel">
          <button class="panel-close" @click="clearHighlight">&times;</button>
          <div class="panel-day" :style="{ background: dayColor(activeSegment.day_index) }">
            Day {{ activeSegment.day_index }}
          </div>
          <div class="panel-route">
            {{ activeSegment.segment.origin_name }} → {{ activeSegment.segment.destination_name }}
          </div>
          <div class="panel-meta">
            <span v-if="activeSegment.segment.distance_km">{{ activeSegment.segment.distance_km }}km</span>
            <span v-if="activeSegment.segment.duration_minutes">约{{ activeSegment.segment.duration_minutes }}分钟</span>
          </div>
        </div>
      </Transition>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, computed } from 'vue'
import { useAMap } from '@/composables/useAMap'
import type { TripSegment, POI, SegmentRouteEntry } from '@/types'

/* eslint-disable @typescript-eslint/no-explicit-any */

// ── Day color palette: derived from the brand landscape palette ──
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

// ── Props ──
const props = defineProps<{
  segments: TripSegment[]
  pois: POI[]
  originLat: number | string | null
  originLng: number | string | null
  destinationLat: number | string | null
  destinationLng: number | string | null
  originName?: string
  destinationName?: string
  /** Per-segment route metadata carrying day association from parent */
  segmentRouteEntries?: SegmentRouteEntry[]
}>()

const emit = defineEmits<{
  (e: 'segment-click', segmentId: string): void
}>()

// ── State ──
const mapContainer = ref<HTMLDivElement | null>(null)
const { loadAMap, loadError } = useAMap()
const mapError = ref<string | null>(null)
const displayedMapError = computed(() => mapError.value || loadError.value)
let mapInstance: any = null
let overlays: any[] = []
const overlayBySegment = new Map<string, any[]>()
const activeSegment = ref<SegmentRouteEntry | null>(null)
const activeDay = ref<number | null>(null)

const VAGUE_ROUTE_POINT_KEYWORDS = ['住宿', '酒店', '民宿', '公寓', '客栈', '住处']

function toNumber(value: number | string | null | undefined): number | null {
  if (value === null || value === undefined || value === '') return null
  const parsed = Number(value)
  return Number.isFinite(parsed) ? parsed : null
}

const originLatNum = computed(() => toNumber(props.originLat))
const originLngNum = computed(() => toNumber(props.originLng))
const destinationLatNum = computed(() => toNumber(props.destinationLat))
const destinationLngNum = computed(() => toNumber(props.destinationLng))

// ── Build meta lookup ──
const metaLookup = computed(() => {
  const map = new Map<string, SegmentRouteEntry>()
  if (props.segmentRouteEntries) {
    for (const m of props.segmentRouteEntries) map.set(m.id, m)
  }
  return map
})

function metaForSegment(seg: TripSegment): SegmentRouteEntry | undefined {
  return metaLookup.value.get(seg.id)
}

function markerColorForPoint(point: { lng: number; lat: number; type: 'origin' | 'waypoint' | 'destination' }): string {
  const matchedMeta = props.segmentRouteEntries?.find((entry) => {
    const seg = entry.segment
    const originLng = toNumber(seg.origin_lng)
    const originLat = toNumber(seg.origin_lat)
    const destinationLng = toNumber(seg.destination_lng)
    const destinationLat = toNumber(seg.destination_lat)

    return isSamePoint(point.lng, point.lat, originLng, originLat)
      || isSamePoint(point.lng, point.lat, destinationLng, destinationLat)
  })

  if (matchedMeta) return dayColor(matchedMeta.day_index)

  return point.type === 'origin'
    ? '#234c5a'
    : point.type === 'destination'
      ? '#668b68'
      : '#d97745'
}

function markerSizeForType(type: 'origin' | 'waypoint' | 'destination'): number {
  return type === 'waypoint' ? 20 : 24
}

function makeMarkerSvg(color: string, type: 'origin' | 'waypoint' | 'destination'): string {
  const size = markerSizeForType(type)
  const radius = size / 2
  const strokeWidth = type === 'waypoint' ? 2 : 3

  return `
    <div style="width:${size}px;height:${size}px;display:flex;align-items:center;justify-content:center;cursor:pointer;">
      <svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" xmlns="http://www.w3.org/2000/svg">
        <circle cx="${radius}" cy="${radius}" r="${radius - strokeWidth}" fill="${color}" stroke="#ffffff" stroke-width="${strokeWidth}" />
      </svg>
    </div>
  `.trim()
}

function makeMarkerContent(
  color: string,
  type: 'origin' | 'waypoint' | 'destination',
  labelText: string,
): string {
  return `
    <div style="display:flex;flex-direction:column;align-items:center;transform:translateY(-6px);pointer-events:auto;">
      <div style="background:${color};color:#fff;padding:2px 8px;border-radius:4px;font-size:12px;white-space:nowrap;line-height:1.4;border:none;box-shadow:none;">${labelText}</div>
      ${makeMarkerSvg(color, type)}
    </div>
  `.trim()
}

function bindMarkerCentering(marker: any, lng: number, lat: number) {
  marker?.on?.('click', () => {
    mapInstance?.setCenter?.([lng, lat], false, 300)
  })
}

function baseOpacityForOverlay(overlay: any): number {
  const style = overlay?.getOptions?.()?.strokeStyle
  return style === 'dashed' ? 0.45 : 0.85
}

function baseWeightForOverlay(overlay: any): number {
  const style = overlay?.getOptions?.()?.strokeStyle
  return style === 'dashed' ? 3 : 4
}

function styleSegmentOverlays(segmentId: string, opts: { opacity?: number; weight?: number }) {
  const segOverlays = overlayBySegment.get(segmentId) || []
  for (const overlay of segOverlays) {
    overlay?.setOptions?.({
      ...(opts.opacity != null ? { strokeOpacity: opts.opacity } : {}),
      ...(opts.weight != null ? { strokeWeight: opts.weight } : {}),
    })
  }
}

function restoreAllSegmentOverlayStyles() {
  for (const [segmentId, segOverlays] of overlayBySegment.entries()) {
    const meta = metaLookup.value.get(segmentId)
    for (const overlay of segOverlays) {
      overlay?.setOptions?.({
        strokeOpacity: baseOpacityForOverlay(overlay),
        strokeWeight: baseWeightForOverlay(overlay),
        strokeColor: meta ? dayColor(meta.day_index) : '#858d87',
      })
    }
  }
}

function isSamePoint(
  lng1: number | null,
  lat1: number | null,
  lng2: number | null,
  lat2: number | null,
): boolean {
  if (lng1 == null || lat1 == null || lng2 == null || lat2 == null) return false
  return Math.abs(lng1 - lng2) < 0.0005 && Math.abs(lat1 - lat2) < 0.0005
}

function isVagueRoutePoint(name: string | undefined): boolean {
  const normalized = (name || '').trim()
  if (!normalized) return true
  return VAGUE_ROUTE_POINT_KEYWORDS.some(keyword => normalized.includes(keyword))
}

// ── Ordered route points for markers ──
const orderedRoutePoints = computed(() => {
  const points: Array<{ lng: number; lat: number; name: string; type: 'origin' | 'waypoint' | 'destination' }> = []

  for (const seg of props.segments) {
    const originLng = toNumber(seg.origin_lng)
    const originLat = toNumber(seg.origin_lat)
    const destinationLng = toNumber(seg.destination_lng)
    const destinationLat = toNumber(seg.destination_lat)

    if (originLng != null && originLat != null && !isVagueRoutePoint(seg.origin_name)) {
      const prev = points[points.length - 1]
      if (!prev || !isSamePoint(prev.lng, prev.lat, originLng, originLat)) {
        points.push({
          lng: originLng,
          lat: originLat,
          name: seg.origin_name,
          type: points.length === 0 ? 'origin' : 'waypoint',
        })
      }
    }

    if (destinationLng != null && destinationLat != null && !isVagueRoutePoint(seg.destination_name)) {
      const prev = points[points.length - 1]
      if (!prev || !isSamePoint(prev.lng, prev.lat, destinationLng, destinationLat)) {
        points.push({
          lng: destinationLng,
          lat: destinationLat,
          name: seg.destination_name,
          type: 'waypoint',
        })
      }
    }
  }

  if (points.length > 1) {
    points[0].type = 'origin'
    points[points.length - 1].type = 'destination'
  }

  return points
})

const hasCoordinates = computed(() => {
  return orderedRoutePoints.value.length > 0 ||
         (originLatNum.value != null && originLngNum.value != null) ||
         (destinationLatNum.value != null && destinationLngNum.value != null)
})

const dayCount = computed(() => {
  if (!props.segmentRouteEntries?.length) return 0
  let max = 0
  for (const m of props.segmentRouteEntries) {
    if (m.day_index > max) max = m.day_index
  }
  return max
})

// ── Parse polyline string to coordinate pairs ──
function parsePolyline(raw: string | null): Array<[number, number]> | null {
  if (!raw) return null

  const trimmed = raw.trim()

  // AMap polyline format: "lng,lat;lng,lat;..."
  if (trimmed.includes(';') || trimmed.includes(',')) {
    const coords = trimmed
      .split(';')
      .map((pair) => {
        const [lngStr, latStr] = pair.split(',')
        const lng = Number(lngStr)
        const lat = Number(latStr)
        return Number.isFinite(lng) && Number.isFinite(lat) ? ([lng, lat] as [number, number]) : null
      })
      .filter((item): item is [number, number] => item !== null)

    if (coords.length >= 2) return coords
  }

  try {
    const parsed = JSON.parse(trimmed)
    if (!Array.isArray(parsed)) return null
    const coords: Array<[number, number]> = []
    for (const p of parsed) {
      const lng = typeof p?.lng === 'number' ? p.lng : typeof p?.longitude === 'number' ? p.longitude : null
      const lat = typeof p?.lat === 'number' ? p.lat : typeof p?.latitude === 'number' ? p.latitude : null
      if (lng != null && lat != null) coords.push([lng, lat])
    }
    return coords.length >= 2 ? coords : null
  } catch {
    return null
  }
}

// ── Per-segment route rendering ──
async function renderSegmentRoutes(AMap: any) {
  const renderable = props.segments.filter(seg => {
    const oLng = toNumber(seg.origin_lng)
    const oLat = toNumber(seg.origin_lat)
    const dLng = toNumber(seg.destination_lng)
    const dLat = toNumber(seg.destination_lat)
    return (oLng != null && oLat != null) || (dLng != null && dLat != null)
  })

  if (renderable.length === 0) return

  for (const seg of renderable) {
    const meta = metaForSegment(seg)
    const color = meta ? dayColor(meta.day_index) : '#858d87'
    const segOverlays: any[] = []

    const oLng = toNumber(seg.origin_lng)
    const oLat = toNumber(seg.origin_lat)
    const dLng = toNumber(seg.destination_lng)
    const dLat = toNumber(seg.destination_lat)

    // 1. Try route_polyline first
    const polylineCoords = parsePolyline(seg.route_polyline)
    if (polylineCoords) {
      const polyline = new AMap.Polyline({
        path: polylineCoords,
        strokeColor: color,
        strokeWeight: 4,
        strokeOpacity: 0.85,
        lineJoin: 'round',
        lineCap: 'round',
        cursor: 'pointer',
        extData: { segmentId: seg.id },
      })
      polyline.on('click', () => handleSegmentClick(seg.id))
      mapInstance.add(polyline)
      overlays.push(polyline)
      segOverlays.push(polyline)
      overlayBySegment.set(seg.id, segOverlays)
      continue
    }

    // 2. Try AMap.Driving
    if (oLng != null && oLat != null && dLng != null && dLat != null && !isSamePoint(oLng, oLat, dLng, dLat)) {
      try {
        const routePath = await new Promise<Array<[number, number]> | null>((resolve) => {
          const driving = new AMap.Driving({
            hideMarkers: true,
            autoFitView: false,
            extensions: 'all',
          })
          driving.search(
            new AMap.LngLat(oLng, oLat),
            new AMap.LngLat(dLng, dLat),
            {},
            (status: string, result: any) => {
              driving.clear()
              if (status === 'complete' && result.routes && result.routes.length > 0) {
                const route = result.routes[0]
                const pts: Array<[number, number]> = []
                for (const step of route.steps) {
                  for (const p of step.path) pts.push([p.lng, p.lat])
                }
                resolve(pts.length > 0 ? pts : null)
              } else {
                resolve(null)
              }
            },
          )
        })

        if (routePath) {
          const polyline = new AMap.Polyline({
            path: routePath,
            strokeColor: color,
            strokeWeight: 4,
            strokeOpacity: 0.85,
            lineJoin: 'round',
            lineCap: 'round',
            cursor: 'pointer',
            extData: { segmentId: seg.id },
          })
          polyline.on('click', () => handleSegmentClick(seg.id))
          mapInstance.add(polyline)
          overlays.push(polyline)
          segOverlays.push(polyline)
          overlayBySegment.set(seg.id, segOverlays)
          continue
        }
      } catch {
        // fall through to straight-line fallback
      }
    }

    // 3. Straight-line dashed fallback
    const fallbackPts: Array<[number, number]> = []
    if (oLng != null && oLat != null) fallbackPts.push([oLng, oLat])
    if (dLng != null && dLat != null && !isSamePoint(oLng, oLat, dLng, dLat)) fallbackPts.push([dLng, dLat])

    if (fallbackPts.length >= 2) {
      const polyline = new AMap.Polyline({
        path: fallbackPts,
        strokeColor: color,
        strokeWeight: 3,
        strokeOpacity: 0.45,
        strokeStyle: 'dashed',
        strokeDasharray: [10, 6],
        lineJoin: 'round',
        lineCap: 'round',
        cursor: 'pointer',
        extData: { segmentId: seg.id },
      })
      polyline.on('click', () => handleSegmentClick(seg.id))
      mapInstance.add(polyline)
      overlays.push(polyline)
      segOverlays.push(polyline)
    }
    overlayBySegment.set(seg.id, segOverlays)
  }
}

// ── Click handler ──
function handleSegmentClick(segmentId: string) {
  activeDay.value = null
  activeSegment.value = metaLookup.value.get(segmentId) || null
  emit('segment-click', segmentId)
}

// ── Highlight API ──
function highlightSegment(id: string) {
  activeDay.value = null
  restoreAllSegmentOverlayStyles()

  const segOverlays = overlayBySegment.get(id)
  if (!segOverlays?.length) return

  const meta = metaLookup.value.get(id)

  for (const [segmentId] of overlayBySegment.entries()) {
    if (segmentId === id) {
      styleSegmentOverlays(segmentId, { opacity: 1, weight: 6 })
    } else {
      styleSegmentOverlays(segmentId, { opacity: 0.08 })
    }
  }

  activeSegment.value = meta || null
}

function clearHighlight() {
  activeDay.value = null
  restoreAllSegmentOverlayStyles()
  activeSegment.value = null
}

function highlightSegmentByDay(dayNum: number) {
  activeDay.value = dayNum

  for (const [segmentId] of overlayBySegment.entries()) {
    const meta = metaLookup.value.get(segmentId)
    if (!meta) continue
    if (meta.day_index === dayNum) {
      styleSegmentOverlays(segmentId, { opacity: 0.96, weight: 5 })
    } else {
      styleSegmentOverlays(segmentId, { opacity: 0.08 })
    }
  }

  const targets = props.segmentRouteEntries?.filter(m => m.day_index === dayNum) || []
  if (!targets.length) {
    activeSegment.value = null
    return
  }

  activeSegment.value = targets[0]
}

// Expose for parent
defineExpose({ highlightSegment, clearHighlight })

function destroyMap() {
  if (mapInstance) {
    mapInstance.destroy()
    mapInstance = null
  }
  overlays = []
  overlayBySegment.clear()
}

function readableMapError(error: unknown): string {
  if (error instanceof Error && error.message) return error.message
  return '地图初始化异常，请检查浏览器控制台和高德 JS API 配置'
}

// ── Map initialization ──
async function initializeMap() {
  if (!hasCoordinates.value) return

  mapError.value = null
  destroyMap()

  try {
    const AMap = await loadAMap()
    if (!mapContainer.value) {
      throw new Error('地图容器尚未就绪')
    }

    mapInstance = new AMap.Map(mapContainer.value, {
      zoom: 6,
      center: [104.0, 35.0],
      mapStyle: 'amap://styles/normal',
      viewMode: '2D',
      features: ['bg', 'road', 'building', 'point'],
    })

    mapInstance.addControl(new AMap.Scale())
    mapInstance.addControl(new AMap.ToolBar({ position: 'RT' }))

    const routePoints = orderedRoutePoints.value

    // Ordered waypoint markers
    routePoints.forEach((point, index) => {
      const markerColor = markerColorForPoint(point)

      const marker = new AMap.Marker({
        position: [point.lng, point.lat],
        title: point.name,
        content: makeMarkerContent(markerColor, point.type, `${index + 1}. ${point.name}`),
        offset: new AMap.Pixel(-markerSizeForType(point.type) / 2, -markerSizeForType(point.type) / 2),
      })
      bindMarkerCentering(marker, point.lng, point.lat)
      mapInstance.add(marker)
      overlays.push(marker)
    })

    // Per-segment route rendering
    await renderSegmentRoutes(AMap)

    // Fallback markers when no valid itinerary waypoints exist
    if (routePoints.length === 0 && originLngNum.value != null && originLatNum.value != null) {
      const marker = new AMap.Marker({
        position: [originLngNum.value, originLatNum.value],
        title: props.originName || '起点',
        content: makeMarkerContent('#0ea5e9', 'origin', props.originName || '起点'),
        offset: new AMap.Pixel(-markerSizeForType('origin') / 2, -markerSizeForType('origin') / 2),
      })
      bindMarkerCentering(marker, originLngNum.value, originLatNum.value)
      mapInstance.add(marker)
      overlays.push(marker)
    }

    if (routePoints.length === 0 && destinationLatNum.value != null && destinationLngNum.value != null &&
        !isSamePoint(originLngNum.value, originLatNum.value, destinationLngNum.value, destinationLatNum.value)) {
      const marker = new AMap.Marker({
        position: [destinationLngNum.value, destinationLatNum.value],
        title: props.destinationName || '终点',
        content: makeMarkerContent('#ef4444', 'destination', props.destinationName || '终点'),
        offset: new AMap.Pixel(-markerSizeForType('destination') / 2, -markerSizeForType('destination') / 2),
      })
      bindMarkerCentering(marker, destinationLngNum.value, destinationLatNum.value)
      mapInstance.add(marker)
      overlays.push(marker)
    }

    // Fit view to show all overlays
    if (overlays.length > 0) {
      mapInstance.setFitView(overlays, false, [60, 60, 60, 60])
    }
  } catch (error) {
    // SDK loading errors are reported by useAMap; initialization errors land here.
    if (!loadError.value) mapError.value = readableMapError(error)
    console.error('[TripMap] initialization failed:', error)
  }
}

onMounted(() => {
  void initializeMap()
})

onBeforeUnmount(() => {
  destroyMap()
})
</script>

<style scoped>
.trip-map-wrapper {
  width: 100%;
  border-radius: var(--radius-md, 12px);
  overflow: hidden;
  box-shadow: var(--shadow-sm);
}

.map-meta {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px;
  padding: 12px;
  background: var(--color-surface, #fff);
  border-bottom: 1px solid var(--color-border, #e5e7eb);
}

.map-meta-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}

.meta-label {
  font-size: 12px;
  color: #94a3b8;
}

.meta-value {
  font-size: 13px;
  color: #334155;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.map-viewport {
  position: relative;
}

.map-container {
  width: 100%;
  height: 400px;
}

.map-placeholder {
  width: 100%;
  height: 200px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  background: var(--color-bg);
  border: 2px dashed #d1d5db;
  border-radius: var(--radius-md, 12px);
  color: #9ca3af;
  font-size: 14px;
}

.placeholder-icon {
  font-size: 32px;
}

.map-retry-button {
  min-height: 34px;
  padding: 6px 14px;
  border: 1px solid var(--color-border, #d1d5db);
  border-radius: 10px;
  background: var(--color-surface, #fff);
  color: var(--color-primary, #234c5a);
  font: inherit;
  cursor: pointer;
}

.map-retry-button:hover {
  border-color: var(--color-primary, #234c5a);
}

/* ── Legend ── */
.map-legend {
  position: absolute;
  top: 12px;
  left: 12px;
  background: rgba(255, 255, 255, 0.92);
  backdrop-filter: blur(6px);
  border-radius: 8px;
  padding: 8px 10px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  z-index: 10;
  font-size: 12px;
}

.legend-title {
  font-weight: 600;
  color: #334155;
  margin-bottom: 2px;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  padding: 2px 4px;
  border-radius: 4px;
  transition: background 0.15s ease;
}

.legend-item:hover {
  background: rgba(0, 0, 0, 0.04);
}

.legend-item-active {
  background: rgba(26, 115, 232, 0.10);
}

.legend-swatch {
  width: 14px;
  height: 4px;
  border-radius: 2px;
  flex-shrink: 0;
}

.legend-label {
  color: #475569;
  font-weight: 500;
}

/* ── Segment info panel ── */
.segment-panel {
  position: absolute;
  bottom: 12px;
  left: 12px;
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(8px);
  border-radius: 10px;
  padding: 14px 16px;
  min-width: 200px;
  max-width: 300px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.12);
  z-index: 10;
}

.panel-close {
  position: absolute;
  top: 6px;
  right: 10px;
  background: none;
  border: none;
  font-size: 18px;
  color: #94a3b8;
  cursor: pointer;
  padding: 0;
  line-height: 1;
  transition: color 0.15s ease;
}

.panel-close:hover {
  color: #334155;
}

.panel-day {
  display: inline-flex;
  align-items: center;
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 8px;
  color: #fff;
}

.panel-route {
  font-size: 14px;
  font-weight: 600;
  color: #1e293b;
  line-height: 1.3;
}

.panel-meta {
  display: flex;
  gap: 10px;
  margin-top: 6px;
  font-size: 12px;
  color: #64748b;
}

/* ── Panel transition ── */
.panel-slide-enter-active,
.panel-slide-leave-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}

.panel-slide-enter-from,
.panel-slide-leave-to {
  opacity: 0;
  transform: translateY(8px);
}

@media (max-width: 768px) {
  .map-meta {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .map-container {
    height: 300px;
  }
}

/* ── Brand v1 ── */
.trip-map-wrapper {
  background: var(--color-surface);
  border: 1px solid var(--color-border-subtle);
  border-radius: 20px;
  box-shadow: none;
  overflow: hidden;
}
.map-meta { background: var(--color-surface-warm); border-color: var(--color-border-subtle); }
.placeholder-icon { width: 56px; height: 56px; object-fit: cover; border-radius: 16px; }
.map-legend, .segment-panel {
  background: rgba(251, 250, 246, 0.94);
  border-color: var(--color-border-subtle);
  border-radius: 14px;
  box-shadow: var(--shadow-md);
  backdrop-filter: blur(12px);
}
</style>
