// 爱游 — 行程列表卡片
// 对齐 web/src/views/TripsView.vue 的 trip-card
// 起→终 + 标题 + 日期/里程 + 状态徽章

import { TripInfo } from '../model/Models'
import { BrandColor, BrandFont, BrandSpace, BrandRadius } from '../common/theme'
import { StatusBadge } from './StatusBadge'
import { formatDate, formatDistance } from '../common/utils'

@Component
export struct TripListItem {
  trip: TripInfo = new TripInfo()
  onClick: (id: string) => void = () => {}

  build() {
    Column() {
      // 头部：起点 —→ 终点（两色圆点）
      Row({ space: BrandSpace.sm }) {
        Circle({ width: 8, height: 8 })
          .fill(BrandColor.primary)
        Text(this.trip.originName)
          .fontSize(BrandFont.caption)
          .fontColor(BrandColor.inkSecondary)
          .layoutWeight(1)
          .maxLines(1)
          .textOverflow({ overflow: TextOverflow.Ellipsis })

        Text('→')
          .fontSize(BrandFont.caption)
          .fontColor(BrandColor.accent)

        Circle({ width: 8, height: 8 })
          .fill(BrandColor.secondary)
        Text(this.trip.destinationName)
          .fontSize(BrandFont.caption)
          .fontColor(BrandColor.inkSecondary)
          .layoutWeight(1)
          .maxLines(1)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
          .textAlign(TextAlign.End)
      }
      .width('100%')
      .padding({ left: BrandSpace.md, right: BrandSpace.md, top: BrandSpace.md })

      // 标题
      Text(this.trip.title)
        .fontSize(BrandFont.title)
        .fontWeight(FontWeight.Bold)
        .fontColor(BrandColor.ink)
        .width('100%')
        .padding({ left: BrandSpace.md, right: BrandSpace.md, top: BrandSpace.sm })
        .maxLines(2)
        .textOverflow({ overflow: TextOverflow.Ellipsis })

      // 元信息：日期 · 里程
      Row({ space: BrandSpace.md }) {
        if (this.trip.startDate || this.trip.endDate) {
          Text(formatDate(this.trip.startDate))
            .fontSize(BrandFont.caption)
            .fontColor(BrandColor.inkSecondary)
        }
        if (this.trip.totalDistanceKm > 0) {
          Text(formatDistance(this.trip.totalDistanceKm))
            .fontSize(BrandFont.caption)
            .fontColor(BrandColor.inkSecondary)
        }
      }
      .width('100%')
      .padding({ left: BrandSpace.md, right: BrandSpace.md, top: 4 })

      // 底部：状态徽章 + 创建时间
      Row() {
        StatusBadge({ status: this.trip.status })
        Blank()
        Text(formatDate(this.trip.createdAt))
          .fontSize(BrandFont.micro)
          .fontColor(BrandColor.inkDisabled)
      }
      .width('100%')
      .padding({ left: BrandSpace.md, right: BrandSpace.md, top: BrandSpace.md, bottom: BrandSpace.md })
      .border({ top: { width: 0.5, color: BrandColor.divider } })
      .margin({ top: BrandSpace.sm })
    }
    .width('100%')
    .backgroundColor(BrandColor.surface)
    .borderRadius(BrandRadius.lg)
    .onClick(() => this.onClick(this.trip.id))
  }
}
