// 爱游 — 设置页
// 品牌化 + 充实设置项：关于 / 缓存 / 隐私协议 / 用户反馈 / 退出登录

import { router } from '@kit.ArkUI'
import { DataStore } from '../service/DataStore'
import { AppHeader } from '../components/AppHeader'
import { BrandColor, BrandFont, BrandSpace, BrandRadius } from '../common/theme'

@Entry
@Component
struct SettingsPage {
  @State cacheSize: string = '12.3 MB'

  private async clearCache(): Promise<void> {
    // 模拟清除缓存
    this.cacheSize = '0 MB'
  }

  private async logout(): Promise<void> {
    const store = DataStore.getInstance()
    await store.clearAll()
    router.replaceUrl({ url: 'pages/LoginPage' })
  }

  build() {
    Column() {
      AppHeader({ title: '设置', onBack: () => router.back() })

      Scroll() {
        Column({ space: BrandSpace.lg }) {
          // 通用分组
          this.sectionGroup('通用', [
            { label: '清除缓存', value: this.cacheSize, action: () => { this.clearCache() } },
          ])

          // 关于分组
          this.sectionGroup('关于', [
            { label: '版本', value: 'v1.0.0', action: () => {} },
            { label: '用户协议', value: '', action: () => {} },
            { label: '隐私政策', value: '', action: () => {} },
          ])

          // 反馈
          this.sectionGroup('帮助', [
            { label: '意见反馈', value: '', action: () => {} },
            { label: '给我们评分', value: '', action: () => {} },
          ])

          // 退出登录
          Button('退出登录')
            .type(ButtonType.Capsule)
            .width('100%')
            .height(48)
            .backgroundColor(BrandColor.surface)
            .fontColor(BrandColor.danger)
            .fontSize(BrandFont.body)
            .margin({ top: BrandSpace.lg })
            .onClick(() => { this.logout() })
        }
        .width('100%')
        .padding({ left: BrandSpace.lg, right: BrandSpace.lg, top: BrandSpace.lg, bottom: BrandSpace.xxl })
      }
      .layoutWeight(1)
      .scrollBar(BarState.Off)
    }
    .width('100%')
    .height('100%')
    .backgroundColor(BrandColor.bg)
  }

  @Builder
  sectionGroup(title: string, items: SettingItem[]) {
    Column({ space: 0 }) {
      Text(title)
        .fontSize(BrandFont.caption)
        .fontColor(BrandColor.inkSecondary)
        .width('100%')
        .padding({ left: BrandSpace.xs, bottom: BrandSpace.sm })

      Column({ space: 0 }) {
        ForEach(items, (item: SettingItem, idx: number) => {
          Row() {
            Text(item.label)
              .fontSize(BrandFont.body)
              .fontColor(BrandColor.ink)
            Blank()
            if (item.value) {
              Text(item.value)
                .fontSize(BrandFont.caption)
                .fontColor(BrandColor.inkSecondary)
            }
            Text('>')
              .fontSize(BrandFont.caption)
              .fontColor(BrandColor.inkDisabled)
              .margin({ left: BrandSpace.sm })
          }
          .width('100%')
          .padding({ left: BrandSpace.md, right: BrandSpace.md, top: BrandSpace.md, bottom: BrandSpace.md })
          .backgroundColor(BrandColor.surface)
          .borderRadius({
            topLeft: idx === 0 ? BrandRadius.md : 0,
            topRight: idx === 0 ? BrandRadius.md : 0,
            bottomLeft: idx === items.length - 1 ? BrandRadius.md : 0,
            bottomRight: idx === items.length - 1 ? BrandRadius.md : 0,
          })
          .border({
            top: idx > 0 ? { width: 0.5, color: BrandColor.divider } : { width: 0 },
          })
          .onClick(() => item.action())
        }, (item: SettingItem, idx: number) => `${idx}`)
      }
      .width('100%')
      .clip(true)
    }
    .width('100%')
    .alignItems(HorizontalAlign.Start)
  }
}

// 设置项结构
interface SettingItem {
  label: string
  value: string
  action: () => void
}
