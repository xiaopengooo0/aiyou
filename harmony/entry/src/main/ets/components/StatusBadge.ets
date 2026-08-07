// 爱游 — 行程状态徽章
// draft/confirmed/ongoing/completed 四态，各色 pill

import { BrandColor, BrandFont, BrandSpace, BrandRadius } from '../common/theme'
import { tripStatusLabel, TripStatusColor } from '../common/theme'

@Component
export struct StatusBadge {
  status: string = 'draft'

  build() {
    Text(tripStatusLabel(this.status))
      .fontSize(BrandFont.micro)
      .fontColor('#FFFFFF')
      .padding({ left: BrandSpace.sm, right: BrandSpace.sm, top: 2, bottom: 2 })
      .backgroundColor(TripStatusColor.get(this.status))
      .borderRadius(BrandRadius.pill)
  }
}
