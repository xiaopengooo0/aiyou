// 爱游 — 行程详情页
// 对齐 web/src/views/TripDetailView.vue
// 深色 Hero + 每日时间线（DAY_COLORS 色环）+ 段落 + POI 卡

import { router } from '@kit.ArkUI'
import { TripInfo, TripDayInfo, TripSegmentInfo, PoiInfo } from '../model/Models'
import { ApiClient } from '../service/ApiClient'
import { AppHeader } from '../components/AppHeader'
import { StatusBadge } from '../components/StatusBadge'
import { RoutePreview } from '../components/RoutePreview'
import { BrandColor, BrandFont, BrandSpace, BrandRadius, DAY_COLORS, PoiTypeColor } from '../common/theme'
import { formatDistance, formatDuration, formatDate } from '../common/utils'

@Entry
@Component
struct TripDetailPage {
  @State trip: TripInfo | null = null
  @State days: TripDayInfo[] = []
  @State loading: boolean = true
  private tripId: string = ''

  aboutToAppear() {
    const params = router.getParams() as Record<string, string>
    this.tripId = params?.['tripId'] || ''
    if (this.tripId) {
      this.loadTrip()
    }
  }

  private async loadTrip(): Promise<void> {
    this.loading = true
    try {
      const result = await ApiClient.getTrip(this.tripId)
      this.trip = new TripInfo(result)
      const dayRecords = result['days'] as Record<string, Object>[]
      this.days = dayRecords
        ? dayRecords.map((d) => {
            const day = new TripDayInfo(d)
            const segRecords = d['segments'] as Record<string, Object>[]
            day.segments = segRecords ? segRecords.map((s) => new TripSegmentInfo(s)) : []
            return day
          })
        : []
    } catch (e) {
      this.trip = null
    } finally {
      this.loading = false
    }
  }

  private dayColor(dayIndex: number): string {
    const idx = (dayIndex - 1) % DAY_COLORS.length
    return DAY_COLORS[idx]
  }

  // 统计所有路段数
  private totalSegmentCount(): number {
    let count = 0
    for (const day of this.days) {
      count += day.segments.length
    }
    return count
  }

  build() {
    Column() {
      AppHeader({
        title: this.trip?.title || '行程详情',
        actionText: '路书',
        onBack: () => router.back(),
        onAction: () => {
          router.pushUrl({ url: 'pages/RoadbookPage', params: { tripId: this.tripId } })
        },
      })

      if (this.loading) {
        Column() {
          Text('加载中...')
            .fontSize(14)
            .fontColor(BrandColor.inkSecondary)
        }
        .layoutWeight(1)
        .width('100%')
        .justifyContent(FlexAlign.Center)
      } else if (this.trip) {
        Scroll() {
          Column({ space: BrandSpace.lg }) {
            // 深色 Hero：起→终 + 标题 + 日期/状态
            this.heroSection()
            // 路线示意图（高德 SDK 接入前的占位）
            RoutePreview({
              origin: this.trip!.originName,
              destination: this.trip!.destinationName,
              segmentCount: this.totalSegmentCount(),
              totalDistance: this.trip!.totalDistanceKm,
              dayCount: this.days.length,
            })
            // 每日时间线
            ForEach(this.days, (day: TripDayInfo) => {
              this.daySection(day)
            }, (day: TripDayInfo) => day.id)
          }
          .width('100%')
          .padding({ bottom: BrandSpace.xxl })
        }
        .layoutWeight(1)
        .scrollBar(BarState.Off)
      } else {
        Column() {
          Text('行程不存在或加载失败')
            .fontSize(14)
            .fontColor(BrandColor.danger)
        }
        .layoutWeight(1)
        .width('100%')
        .justifyContent(FlexAlign.Center)
      }
    }
    .width('100%')
    .height('100%')
    .backgroundColor(BrandColor.bg)
  }

  @Builder
  heroSection() {
    Column({ space: BrandSpace.sm }) {
      // 起 → 终
      Row({ space: BrandSpace.sm }) {
        Text(this.trip!.originName)
          .fontSize(BrandFont.body)
          .fontColor('#FFFFFF')
          .layoutWeight(1)
          .maxLines(1)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
        Text('→')
          .fontSize(BrandFont.body)
          .fontColor(BrandColor.accent)
        Text(this.trip!.destinationName)
          .fontSize(BrandFont.body)
          .fontColor('#FFFFFF')
          .layoutWeight(1)
          .maxLines(1)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
          .textAlign(TextAlign.End)
      }
      .width('100%')

      // 标题
      Text(this.trip!.title)
        .fontSize(BrandFont.hero)
        .fontWeight(FontWeight.Bold)
        .fontColor('#FFFFFF')
        .width('100%')

      // 日期 + 状态
      Row() {
        if (this.trip!.startDate || this.trip!.endDate) {
          Text(`${formatDate(this.trip!.startDate)} ~ ${formatDate(this.trip!.endDate)}`)
            .fontSize(BrandFont.caption)
            .fontColor('#E5DFD3')
        }
        Blank()
        StatusBadge({ status: this.trip!.status })
      }
      .width('100%')

      // 里程
      if (this.trip!.totalDistanceKm > 0) {
        Text(`全程约 ${formatDistance(this.trip!.totalDistanceKm)}`)
          .fontSize(BrandFont.caption)
          .fontColor('#E5DFD3')
          .width('100%')
      }
    }
    .width('100%')
    .padding(BrandSpace.lg)
    .backgroundColor(BrandColor.primary)
    .borderRadius({ bottomLeft: BrandRadius.lg, bottomRight: BrandRadius.lg })
  }

  @Builder
  daySection(day: TripDayInfo) {
    Row({ space: BrandSpace.md }) {
      // 左侧色环标记 D1/D2/...
      Column() {
        Text(`D${day.dayIndex}`)
          .fontSize(BrandFont.body)
          .fontWeight(FontWeight.Bold)
          .fontColor('#FFFFFF')
          .width(36)
          .height(36)
          .textAlign(TextAlign.Center)
          .borderRadius(999)
          .backgroundColor(this.dayColor(day.dayIndex))
        // 竖脊
        Column()
          .width(2)
          .layoutWeight(1)
          .backgroundColor(BrandColor.divider)
          .margin({ top: 4 })
      }
      .width(36)
      .alignItems(HorizontalAlign.Center)

      // 右侧日卡片
      Column({ space: BrandSpace.sm }) {
        // 标题行：住宿城市 + 统计
        Row() {
          Text(day.stayCity ? day.stayCity : `第 ${day.dayIndex} 天`)
            .fontSize(BrandFont.title)
            .fontWeight(FontWeight.Bold)
            .fontColor(BrandColor.ink)
            .layoutWeight(1)
            .maxLines(1)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
          if (day.totalDistanceKm > 0) {
            Text(formatDistance(day.totalDistanceKm))
              .fontSize(BrandFont.caption)
              .fontColor(BrandColor.inkSecondary)
          }
        }
        .width('100%')

        // 摘要
        if (day.summary) {
          Text(day.summary)
            .fontSize(BrandFont.caption)
            .fontColor(BrandColor.inkSecondary)
            .lineHeight(20)
            .width('100%')
        }

        // 段落
        ForEach(day.segments, (seg: TripSegmentInfo) => {
          this.segmentItem(seg)
        }, (seg: TripSegmentInfo) => seg.id)
      }
      .layoutWeight(1)
      .padding(BrandSpace.md)
      .backgroundColor(BrandColor.surface)
      .borderRadius(BrandRadius.md)
    }
    .width('100%')
    .alignItems(VerticalAlign.Top)
  }

  @Builder
  segmentItem(seg: TripSegmentInfo) {
    Column({ space: 4 }) {
      // 起→终
      Row({ space: BrandSpace.sm }) {
        Text(seg.originName)
          .fontSize(BrandFont.caption)
          .fontColor(BrandColor.ink)
          .layoutWeight(1)
          .maxLines(1)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
        Text('→')
          .fontSize(BrandFont.caption)
          .fontColor(BrandColor.inkSecondary)
        Text(seg.destinationName)
          .fontSize(BrandFont.caption)
          .fontColor(BrandColor.ink)
          .layoutWeight(1)
          .maxLines(1)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
          .textAlign(TextAlign.End)
      }
      .width('100%')

      // 距离 · 时长
      Row({ space: BrandSpace.md }) {
        if (seg.distanceKm > 0) {
          Text(formatDistance(seg.distanceKm))
            .fontSize(BrandFont.micro)
            .fontColor(BrandColor.inkSecondary)
        }
        if (seg.durationMinutes > 0) {
          Text(formatDuration(seg.durationMinutes))
            .fontSize(BrandFont.micro)
            .fontColor(BrandColor.inkSecondary)
        }
      }
      .width('100%')

      // 备注
      if (seg.notes) {
        Text(seg.notes)
          .fontSize(BrandFont.micro)
          .fontColor(BrandColor.inkSecondary)
          .width('100%')
          .padding({ left: BrandSpace.xs })
          .border({ left: { width: 2, color: BrandColor.divider } })
      }

      // POI 推荐
      if (seg.poiRecommendations.length > 0) {
        Column({ space: BrandSpace.xs }) {
          ForEach(seg.poiRecommendations, (poi: PoiInfo) => {
            this.poiItem(poi)
          }, (poi: PoiInfo) => poi.id)
        }
        .width('100%')
        .margin({ top: BrandSpace.xs })
      }
    }
    .width('100%')
    .padding({ top: BrandSpace.sm, bottom: BrandSpace.sm })
    .border({ top: { width: 0.5, color: BrandColor.divider } })
  }

  @Builder
  poiItem(poi: PoiInfo) {
    Row({ space: BrandSpace.sm }) {
      // 类型色条
      Column()
        .width(3)
        .height(28)
        .backgroundColor(PoiTypeColor.get(poi.type))
        .borderRadius(2)

      Column({ space: 2 }) {
        Row({ space: BrandSpace.xs }) {
          Text(poi.name)
            .fontSize(BrandFont.caption)
            .fontWeight(FontWeight.Medium)
            .fontColor(BrandColor.ink)
            .layoutWeight(1)
            .maxLines(1)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
          // 星级
          if (poi.rating > 0) {
            Row({ space: 2 }) {
              Text('★')
                .fontSize(10)
                .fontColor(BrandColor.accent)
              Text(poi.rating.toFixed(1))
                .fontSize(10)
                .fontColor(BrandColor.inkSecondary)
            }
          }
        }
        .width('100%')

        // 类型 + 绕行距离
        Row({ space: BrandSpace.sm }) {
          Text(poi.type)
            .fontSize(BrandFont.micro)
            .fontColor(PoiTypeColor.get(poi.type))
          if (poi.detourDistanceKm > 0) {
            Text(`绕行 ${poi.detourDistanceKm}km`)
              .fontSize(BrandFont.micro)
              .fontColor(BrandColor.inkSecondary)
          }
        }
      }
      .layoutWeight(1)
      .alignItems(HorizontalAlign.Start)
    }
    .width('100%')
  }
}
