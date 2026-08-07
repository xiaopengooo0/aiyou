// 爱游 — 发现 Tab 入口
// 顶部 3 个子页切换（POI 搜索 / 热门路线 / 攻略来源）
// 用内嵌 Tabs 实现，避免再开全屏页

import { PoiSearchPage } from './PoiSearchPage'
import { DiscoverRoutesPage } from './DiscoverRoutesPage'
import { ContentSourcesPage } from './ContentSourcesPage'
import { CollectionAdminPage } from './CollectionAdminPage'
import { AppHeader } from '../../components/AppHeader'
import { BrandColor, BrandFont, BrandSpace } from '../../common/theme'

@Component
export struct DiscoverPage {
  @State subTab: number = 0

  build() {
    Column() {
      AppHeader({ title: '发现', showBack: false })

      // 子页切换条（可横向滚动，容纳 4 项）
      Scroll() {
        Row() {
          this.subTabItem('沿途探索', 0)
          this.subTabItem('热门路线', 1)
          this.subTabItem('攻略来源', 2)
          this.subTabItem('数据采集', 3)
        }
        .padding({ left: BrandSpace.lg, right: BrandSpace.lg })
      }
      .scrollable(ScrollDirection.Horizontal)
      .scrollBar(BarState.Off)
      .width('100%')
      .padding({ bottom: BrandSpace.sm })
      .backgroundColor(BrandColor.bg)

      // 子页内容
      if (this.subTab === 0) {
        PoiSearchPage()
      } else if (this.subTab === 1) {
        DiscoverRoutesPage()
      } else if (this.subTab === 2) {
        ContentSourcesPage()
      } else {
        CollectionAdminPage()
      }
    }
    .width('100%')
    .height('100%')
    .backgroundColor(BrandColor.bg)
  }

  @Builder
  subTabItem(label: string, index: number) {
    Column({ space: 4 }) {
      Text(label)
        .fontSize(BrandFont.body)
        .fontWeight(this.subTab === index ? FontWeight.Bold : FontWeight.Normal)
        .fontColor(this.subTab === index ? BrandColor.primary : BrandColor.inkSecondary)
      // 下划线指示器
      Column()
        .width(this.subTab === index ? 24 : 0)
        .height(2)
        .backgroundColor(BrandColor.primary)
        .borderRadius(1)
    }
    .padding({ top: BrandSpace.sm, bottom: BrandSpace.xs, left: BrandSpace.md, right: BrandSpace.md })
    .onClick(() => { this.subTab = index })
  }
}
