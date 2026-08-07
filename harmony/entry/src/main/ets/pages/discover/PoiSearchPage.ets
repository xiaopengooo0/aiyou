// 爱游 — POI 搜索页
// 对齐 web/src/views/PoiSearchView.vue
// 关键词 + 城市 → 搜索 → POI 卡列表

import { ApiClient } from '../../service/ApiClient'
import { PoiSearchResult } from '../../model/Models'
import { PoiCard } from '../../components/PoiCard'
import { EmptyState } from '../../components/EmptyState'
import { BrandColor, BrandFont, BrandSpace, BrandRadius } from '../../common/theme'

@Component
export struct PoiSearchPage {
  @State keyword: string = ''
  @State city: string = ''
  @State results: PoiSearchResult[] = []
  @State loading: boolean = false
  @State searched: boolean = false

  private async onSearch(): Promise<void> {
    const kw = this.keyword.trim()
    if (!kw) return
    this.loading = true
    this.searched = true
    try {
      const result = await ApiClient.searchPois(kw, this.city.trim() || undefined)
      const pois = result['pois'] as Object[]
      this.results = pois ? pois.map((p) => new PoiSearchResult(p as Record<string, Object>)) : []
    } catch (e) {
      this.results = []
    } finally {
      this.loading = false
    }
  }

  build() {
    Column() {
      // 搜索栏
      Row({ space: BrandSpace.sm }) {
        TextInput({ placeholder: '关键词（如：西湖）', text: this.keyword })
          .layoutWeight(2)
          .fontSize(BrandFont.body)
          .backgroundColor(BrandColor.surface)
          .borderRadius(BrandRadius.md)
          .onChange((v: string) => { this.keyword = v })
        TextInput({ placeholder: '城市（可选）', text: this.city })
          .layoutWeight(1)
          .fontSize(BrandFont.body)
          .backgroundColor(BrandColor.surface)
          .borderRadius(BrandRadius.md)
          .onChange((v: string) => { this.city = v })
        Button('搜索')
          .type(ButtonType.Capsule)
          .height(40)
          .backgroundColor(BrandColor.primary)
          .fontColor('#FFFFFF')
          .enabled(this.keyword.trim().length > 0 && !this.loading)
          .onClick(() => { this.onSearch() })
      }
      .width('100%')
      .padding({ left: BrandSpace.lg, right: BrandSpace.lg, top: BrandSpace.md, bottom: BrandSpace.md })

      // 内容区
      if (this.loading) {
        Column() {
          Text('搜索中...')
            .fontSize(BrandFont.body)
            .fontColor(BrandColor.inkSecondary)
        }
        .layoutWeight(1)
        .width('100%')
        .justifyContent(FlexAlign.Center)
      } else if (this.results.length > 0) {
        Scroll() {
          Column({ space: BrandSpace.sm }) {
            ForEach(this.results, (poi: PoiSearchResult) => {
              PoiCard({ poi: poi })
            }, (poi: PoiSearchResult, idx: number) => `${idx}-${poi.name}`)
          }
          .width('100%')
          .padding({ left: BrandSpace.lg, right: BrandSpace.lg, bottom: BrandSpace.xl })
        }
        .layoutWeight(1)
        .scrollBar(BarState.Off)
      } else if (this.searched) {
        EmptyState({ message: '未找到相关地点', hint: '换个关键词试试' })
      } else {
        // 初始态：快捷搜索词
        Column({ space: BrandSpace.lg }) {
          Blank().layoutWeight(1)
          Column({ space: BrandSpace.sm }) {
            Text('沿途探索')
              .fontSize(BrandFont.hero)
              .fontWeight(FontWeight.Bold)
              .fontColor(BrandColor.primary)
            Text('搜索景点、餐饮、加油站、住宿...')
              .fontSize(BrandFont.caption)
              .fontColor(BrandColor.inkSecondary)
          }
          .alignItems(HorizontalAlign.Center)

          // 快捷词
          Row({ space: BrandSpace.sm }) {
            ForEach(['西湖', '火锅', '加油站', '酒店'], (word: string) => {
              Text(word)
                .fontSize(BrandFont.caption)
                .fontColor(BrandColor.primary)
                .padding({ left: BrandSpace.md, right: BrandSpace.md, top: BrandSpace.sm, bottom: BrandSpace.sm })
                .backgroundColor(BrandColor.surface)
                .borderRadius(BrandRadius.pill)
                .border({ width: 1, color: BrandColor.divider })
                .onClick(() => {
                  this.keyword = word
                  this.onSearch()
                })
            }, (word: string) => word)
          }
          Blank().layoutWeight(1)
        }
        .layoutWeight(1)
        .width('100%')
        .justifyContent(FlexAlign.Center)
        .alignItems(HorizontalAlign.Center)
      }
    }
    .width('100%')
    .height('100%')
    .backgroundColor(BrandColor.bg)
  }
}
