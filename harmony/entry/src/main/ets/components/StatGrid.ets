// 爱游 — 个人中心统计指标网格
// 对齐 web/src/views/ProfileView.vue 的 stats-grid
// 4 指标：总行程 / 总公里 / 到访城市 / 车辆数

import { BrandColor, BrandFont, BrandSpace, BrandRadius } from '../common/theme'

@Component
export struct StatGrid {
  tripCount: number = 0
  totalDistance: number = 0
  cityCount: number = 0
  vehicleCount: number = 0

  build() {
    Row() {
      this.statItem(`${this.tripCount}`, '总行程')
      this.divider()
      this.statItem(this.formatKm(this.totalDistance), '总公里')
      this.divider()
      this.statItem(`${this.cityCount}`, '到访城市')
      this.divider()
      this.statItem(`${this.vehicleCount}`, '车辆')
    }
    .width('100%')
    .padding({ top: BrandSpace.lg, bottom: BrandSpace.lg })
    .backgroundColor(BrandColor.surface)
    .borderRadius(BrandRadius.lg)
    .justifyContent(FlexAlign.SpaceAround)
  }

  private formatKm(km: number): string {
    if (km >= 10000) return `${(km / 10000).toFixed(1)}万`
    return `${km}`
  }

  @Builder
  statItem(value: string, label: string) {
    Column({ space: 4 }) {
      Text(value)
        .fontSize(22)
        .fontWeight(FontWeight.Bold)
        .fontColor(BrandColor.primary)
      Text(label)
        .fontSize(BrandFont.micro)
        .fontColor(BrandColor.inkSecondary)
    }
    .layoutWeight(1)
    .alignItems(HorizontalAlign.Center)
  }

  @Builder
  divider() {
    Column()
      .width(0.5)
      .height(28)
      .backgroundColor(BrandColor.divider)
  }
}
