// 爱游 — AI 行程总览卡
// 对齐 web/src/components/TripCardView.vue
// 由 AI 在对话中产出，用户可确认创建为正式行程

import { TripCard, TripCardDay } from '../model/Models'
import { BrandColor, BrandFont, BrandSpace, BrandRadius } from '../common/theme'

@Component
export struct TripCardView {
  card: TripCard | null = null
  // 确认创建草稿回调（由 ChatPage 注入）
  onConfirm: ((draftId: string) => void) | null = null
  @State expanded: boolean = false
  @State confirming: boolean = false

  build() {
    if (this.card) {
      Column() {
        // 头部：深海青底，起→终 + 行程名
        Column({ space: BrandSpace.xs }) {
          Row({ space: BrandSpace.sm }) {
            Text(this.card!.origin)
              .fontSize(BrandFont.caption)
              .fontColor('#FFFFFF')
              .layoutWeight(1)
              .maxLines(1)
              .textOverflow({ overflow: TextOverflow.Ellipsis })
            Text('→')
              .fontSize(BrandFont.caption)
              .fontColor('#D97745')
            Text(this.card!.destination)
              .fontSize(BrandFont.caption)
              .fontColor('#FFFFFF')
              .layoutWeight(1)
              .maxLines(1)
              .textOverflow({ overflow: TextOverflow.Ellipsis })
              .textAlign(TextAlign.End)
          }
          .width('100%')

          Text(this.card!.tripName)
            .fontSize(BrandFont.title)
            .fontWeight(FontWeight.Bold)
            .fontColor('#FFFFFF')
            .maxLines(2)
        }
        .width('100%')
        .padding(BrandSpace.lg)
        .backgroundColor(BrandColor.primary)
        .borderRadius({ topLeft: BrandRadius.lg, topRight: BrandRadius.lg })

        // 关键指标网格
        Row() {
          this.metric(`${this.card!.totalDays}`, '天')
          this.metric(this.vehicleLabel(this.card!.vehicleType), '车型')
          this.metric(`${this.totalDistance()}`, '公里')
          this.metric(`${this.totalSegments()}`, '路段')
        }
        .width('100%')
        .padding(BrandSpace.md)
        .backgroundColor(BrandColor.surface)
        .justifyContent(FlexAlign.SpaceAround)

        // 每日行程列表（可展开）
        if (this.expanded && this.card!.itinerary.length > 0) {
          Column({ space: BrandSpace.sm }) {
            ForEach(this.card!.itinerary, (day: TripCardDay) => {
              this.dayItem(day)
            }, (day: TripCardDay) => `${day.day}`)
          }
          .width('100%')
          .padding(BrandSpace.md)
        }

        // 底部操作
        Row() {
          Text(this.expanded ? '收起' : `展开全部 ${this.card!.totalDays} 天`)
            .fontSize(BrandFont.caption)
            .fontColor(BrandColor.primary)
            .layoutWeight(1)
            .onClick(() => {
              this.expanded = !this.expanded
            })

          if (this.card!.draftId && this.card!.draftStatus === 'pending') {
            Button(this.confirming ? '创建中...' : '确认并创建行程')
              .type(ButtonType.Capsule)
              .fontSize(BrandFont.caption)
              .height(32)
              .backgroundColor(BrandColor.primary)
              .fontColor('#FFFFFF')
              .enabled(!this.confirming)
              .onClick(() => {
                if (this.onConfirm && this.card!.draftId) {
                  this.confirming = true
                  this.onConfirm(this.card!.draftId)
                }
              })
          }
        }
        .width('100%')
        .padding(BrandSpace.md)
        .backgroundColor(BrandColor.surface)
        .borderRadius({ bottomLeft: BrandRadius.lg, bottomRight: BrandRadius.lg })
        .border({ top: { width: 1, color: BrandColor.divider } })
      }
      .width('100%')
      .borderRadius(BrandRadius.lg)
      .clip(true)
    }
  }

  @Builder
  metric(value: string, label: string) {
    Column({ space: 2 }) {
      Text(value)
        .fontSize(BrandFont.title)
        .fontWeight(FontWeight.Bold)
        .fontColor(BrandColor.primary)
      Text(label)
        .fontSize(BrandFont.micro)
        .fontColor(BrandColor.inkSecondary)
    }
    .alignItems(HorizontalAlign.Center)
  }

  @Builder
  dayItem(day: TripCardDay) {
    Column({ space: 4 }) {
      Row({ space: BrandSpace.sm }) {
        Text(`D${day.day}`)
          .fontSize(BrandFont.caption)
          .fontWeight(FontWeight.Bold)
          .fontColor('#FFFFFF')
          .backgroundColor(BrandColor.primary)
          .borderRadius(BrandRadius.sm)
          .padding({ left: 6, right: 6, top: 2, bottom: 2 })
        Text(day.title)
          .fontSize(BrandFont.body)
          .fontWeight(FontWeight.Medium)
          .fontColor(BrandColor.ink)
          .layoutWeight(1)
          .maxLines(1)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
      }
      .width('100%')

      if (day.description) {
        Text(day.description)
          .fontSize(BrandFont.caption)
          .fontColor(BrandColor.inkSecondary)
          .maxLines(2)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
      }

      // 驾驶段落
      ForEach(day.driveSegments, (seg) => {
        Text(`${seg.origin} → ${seg.destination}${seg.distance ? ` · ${seg.distance}km` : ''}`)
          .fontSize(BrandFont.micro)
          .fontColor(BrandColor.inkSecondary)
          .padding({ left: BrandSpace.lg })
      }, (seg, idx) => `${day.day}-${idx}`)

      // 住宿
      if (day.accommodationLocation) {
        Text(`夜宿：${day.accommodationLocation}`)
          .fontSize(BrandFont.micro)
          .fontColor(BrandColor.secondary)
          .padding({ left: BrandSpace.lg })
      }
    }
    .width('100%')
    .alignItems(HorizontalAlign.Start)
    .padding({ top: BrandSpace.sm, bottom: BrandSpace.sm })
    .border({ top: { width: 0.5, color: BrandColor.divider } })
  }

  // 工具方法
  private vehicleLabel(type: string): string {
    switch (type) {
      case 'oil': return '燃油车'
      case 'electric': return '电动车'
      case 'hybrid': return '混动车'
      default: return type || '自驾'
    }
  }

  private totalDistance(): number {
    if (!this.card) return 0
    let sum = 0
    for (const day of this.card.itinerary) {
      for (const seg of day.driveSegments) {
        sum += seg.distance
      }
    }
    return Math.round(sum)
  }

  private totalSegments(): number {
    if (!this.card) return 0
    let count = 0
    for (const day of this.card.itinerary) {
      count += day.driveSegments.length
    }
    return count
  }
}
