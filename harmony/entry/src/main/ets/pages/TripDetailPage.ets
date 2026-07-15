// 爱游 — 行程详情页

import { TripInfo, TripDayInfo, TripSegmentInfo } from '../model/Models'
import { ApiClient } from '../service/ApiClient'
import { formatDistance, formatDuration } from '../common/utils'
import { router } from '@kit.ArkUI'

@Entry
@Component
struct TripDetailPage {
  @State trip: TripInfo | null = null
  @State days: TripDayInfo[] = []
  private tripId: string = ''

  aboutToAppear() {
    const params = router.getParams() as Record<string, string>
    this.tripId = params?.['tripId'] || ''
    if (this.tripId) {
      this.loadTrip()
    }
  }

  async loadTrip() {
    try {
      const result = await ApiClient.getTrip(this.tripId)
      this.trip = new TripInfo(result)
      const dayRecords = result['days'] as Record<string, Object>[]
      this.days = dayRecords ? dayRecords.map((d) => {
        const day = new TripDayInfo(d)
        const segRecords = d['segments'] as Record<string, Object>[]
        day.segments = segRecords ? segRecords.map((s) => new TripSegmentInfo(s)) : []
        return day
      }) : []
    } catch (e) {
      console.error('Failed to load trip:', e)
    }
  }

  build() {
    Column() {
      // 顶部导航
      Row() {
        Text('< 返回')
          .fontSize(16)
          .fontColor('#1890ff')
          .onClick(() => router.back())
        Text(this.trip?.title || '行程详情')
          .fontSize(18)
          .fontWeight(FontWeight.Bold)
          .layoutWeight(1)
          .textAlign(TextAlign.Center)
        Text('路书')
          .fontSize(14)
          .fontColor('#1890ff')
          .onClick(() => {
            router.pushUrl({ url: 'pages/RoadbookPage', params: { tripId: this.tripId } })
          })
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 12, bottom: 12 })

      Divider()

      Scroll() {
        Column() {
          // 行程概要
          if (this.trip) {
            Row() {
              Column() {
                Text(this.trip.originName).fontSize(14)
                Text('→').fontSize(14).fontColor('#999').margin({ top: 4, bottom: 4 })
                Text(this.trip.destinationName).fontSize(14)
              }
              .alignItems(HorizontalAlign.Start)
              Blank()
              Column() {
                Text(`${this.trip.startDate || '?'} ~ ${this.trip.endDate || '?'}`).fontSize(12).fontColor('#666')
                Text(this.trip.totalDistanceKm ? `${this.trip.totalDistanceKm}km` : '').fontSize(12).fontColor('#666')
              }
              .alignItems(HorizontalAlign.End)
            }
            .width('100%')
            .padding(16)
            .backgroundColor('#fff')
            .borderRadius(8)
          }

          // 每日行程
          ForEach(this.days, (day: TripDayInfo) => {
            Column() {
              Text(`Day ${day.dayIndex}${day.stayCity ? ` — ${day.stayCity}` : ''}`)
                .fontSize(16)
                .fontWeight(FontWeight.Bold)
                .margin({ top: 16, bottom: 8 })

              if (day.summary) {
                Text(day.summary).fontSize(14).fontColor('#666').margin({ bottom: 8 })
              }

              ForEach(day.segments, (seg: TripSegmentInfo) => {
                Row() {
                  Text(`第${seg.segmentIndex}段: ${seg.originName} → ${seg.destinationName}`)
                    .fontSize(14)
                    .layoutWeight(1)
                  if (seg.distanceKm) {
                    Text(formatDistance(seg.distanceKm))
                      .fontSize(12)
                      .fontColor('#999')
                  }
                }
                .width('100%')
                .padding(8)
                .backgroundColor('#f9f9f9')
                .borderRadius(4)
                .margin({ bottom: 4 })
              })
            }
            .width('100%')
            .padding({ left: 16, right: 16 })
          })
        }
      }
      .layoutWeight(1)
    }
    .height('100%')
    .width('100%')
    .backgroundColor('#f5f5f5')
  }
}
