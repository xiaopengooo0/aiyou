// 爱游 — POI 搜索结果卡
// 对齐 web/src/views/PoiSearchView.vue 的 POI 卡片
// 类型色条 + 名称 + 地址 + 电话

import { PoiSearchResult } from '../model/Models'
import { BrandColor, BrandFont, BrandSpace, BrandRadius, PoiTypeColor } from '../common/theme'

@Component
export struct PoiCard {
  poi: PoiSearchResult = new PoiSearchResult()

  build() {
    Row({ space: BrandSpace.sm }) {
      // 类型色条
      Column()
        .width(4)
        .height(48)
        .backgroundColor(PoiTypeColor.get(this.poi.type))
        .borderRadius(2)

      Column({ space: 4 }) {
        // 类型徽章 + 名称
        Row({ space: BrandSpace.xs }) {
          Text(this.poi.type)
            .fontSize(BrandFont.micro)
            .fontColor(PoiTypeColor.get(this.poi.type))
            .padding({ left: 4, right: 4, top: 1, bottom: 1 })
            .border({ width: 0.5, color: PoiTypeColor.get(this.poi.type) })
            .borderRadius(3)
          Text(this.poi.name)
            .fontSize(BrandFont.body)
            .fontWeight(FontWeight.Medium)
            .fontColor(BrandColor.ink)
            .layoutWeight(1)
            .maxLines(1)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
        }
        .width('100%')

        // 地址
        if (this.poi.address) {
          Text(this.poi.address)
            .fontSize(BrandFont.caption)
            .fontColor(BrandColor.inkSecondary)
            .maxLines(1)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
        }

        // 电话
        if (this.poi.tel) {
          Text(`电话：${this.poi.tel}`)
            .fontSize(BrandFont.micro)
            .fontColor(BrandColor.inkSecondary)
        }
      }
      .layoutWeight(1)
      .alignItems(HorizontalAlign.Start)
    }
    .width('100%')
    .padding(BrandSpace.md)
    .backgroundColor(BrandColor.surface)
    .borderRadius(BrandRadius.md)
  }
}
