// 爱游 — 攻略来源页
// 对齐 web/src/views/ContentSourcesView.vue
// 类型过滤 + 来源卡列表

import { ApiClient } from '../../service/ApiClient'
import { ContentSource } from '../../model/Models'
import { SourceCard } from '../../components/SourceCard'
import { EmptyState } from '../../components/EmptyState'
import { BrandColor, BrandFont, BrandSpace, BrandRadius } from '../../common/theme'

// 过滤类型
interface FilterType {
  key: string  // '' 表示全部
  label: string
}

const FILTERS: FilterType[] = [
  { key: '', label: '全部' },
  { key: 'official', label: '官方' },
  { key: 'article', label: '文章' },
  { key: 'video', label: '视频' },
  { key: 'blog', label: '博客' },
  { key: 'social', label: '社交' },
]

@Component
export struct ContentSourcesPage {
  @State sources: ContentSource[] = []
  @State activeFilter: string = ''
  @State loading: boolean = true

  async aboutToAppear() {
    await this.loadSources()
  }

  private async loadSources(): Promise<void> {
    this.loading = true
    try {
      const result = await ApiClient.getSources(this.activeFilter || undefined)
      const arr = this.toArray(result)
      this.sources = arr.map((s) => new ContentSource(s))
    } catch (e) {
      this.sources = []
    } finally {
      this.loading = false
    }
  }

  private toArray(result: Record<string, Object>): Record<string, Object>[] {
    const items = result['items'] as Object[]
    if (items) return items as Record<string, Object>[]
    return Object.values(result) as Record<string, Object>[]
  }

  private async onFilter(key: string): Promise<void> {
    if (this.activeFilter === key) return
    this.activeFilter = key
    await this.loadSources()
  }

  build() {
    Column() {
      // 过滤 Chip 行（水平滚动）
      Scroll() {
        Row({ space: BrandSpace.sm }) {
          ForEach(FILTERS, (f: FilterType) => {
            Text(f.label)
              .fontSize(BrandFont.caption)
              .fontColor(this.activeFilter === f.key ? '#FFFFFF' : BrandColor.inkSecondary)
              .padding({ left: BrandSpace.md, right: BrandSpace.md, top: 6, bottom: 6 })
              .backgroundColor(this.activeFilter === f.key ? BrandColor.primary : BrandColor.surface)
              .borderRadius(BrandRadius.pill)
              .border({ width: 1, color: this.activeFilter === f.key ? BrandColor.primary : BrandColor.divider })
              .onClick(() => { this.onFilter(f.key) })
          }, (f: FilterType) => f.key)
        }
        .padding({ left: BrandSpace.lg, right: BrandSpace.lg })
      }
      .scrollable(ScrollDirection.Horizontal)
      .scrollBar(BarState.Off)
      .width('100%')
      .padding({ top: BrandSpace.md, bottom: BrandSpace.sm })

      // 内容区
      if (this.loading) {
        Column() {
          Text('加载中...')
            .fontSize(14)
            .fontColor(BrandColor.inkSecondary)
        }
        .layoutWeight(1)
        .width('100%')
        .justifyContent(FlexAlign.Center)
      } else if (this.sources.length === 0) {
        EmptyState({ message: '暂无攻略来源', hint: '运行采集任务后这里会有内容' })
      } else {
        Scroll() {
          Column({ space: BrandSpace.sm }) {
            ForEach(this.sources, (source: ContentSource) => {
              SourceCard({ source: source })
            }, (source: ContentSource) => source.id)
          }
          .width('100%')
          .padding({ left: BrandSpace.lg, right: BrandSpace.lg, bottom: BrandSpace.xl })
        }
        .layoutWeight(1)
        .scrollBar(BarState.Off)
      }
    }
    .width('100%')
    .height('100%')
    .backgroundColor(BrandColor.bg)
  }
}
