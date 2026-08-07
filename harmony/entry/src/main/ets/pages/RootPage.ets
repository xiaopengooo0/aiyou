// 爱游 — 应用根容器
// 全局底部 4 Tab 导航壳，对齐 web 侧边栏导航语义
// 首页(聊天) / 行程 / 发现 / 我的
// 负责：登录态守卫、token 失效跳登录、Tab 切换

import { common } from '@kit.AbilityKit'
import { router } from '@kit.ArkUI'
import { DataStore } from '../service/DataStore'
import { EVENT_UNAUTHORIZED } from '../service/HttpClient'
import { BrandColor, BrandSpace, BrandFont } from '../common/theme'
import { TAB_CHAT, TAB_TRIPS, TAB_DISCOVER, TAB_PROFILE, ROUTE_LOGIN } from '../common/constants'
import { ChatPage } from './chat/ChatPage'
import { TripsPage } from './trips/TripsPage'
import { DiscoverPage } from './discover/DiscoverPage'
import { ProfilePage } from './profile/ProfilePage'

@Entry
@Component
struct RootPage {
  @State currentTab: number = TAB_CHAT
  @State hasToken: boolean = false
  // 监听跨页 Tab 切换请求（如 TripsPage 的"新建"按钮切到首页）
  @StorageLink('navigateTab') @Watch('onNavigateTabChange') navigateTab: number = -1

  // 跨页 Tab 切换请求回调
  onNavigateTabChange(): void {
    if (this.navigateTab >= 0) {
      this.currentTab = this.navigateTab
      this.navigateTab = -1 // 消费后重置
    }
  }

  async aboutToAppear() {
    // 登录态守卫：无 token 直接跳登录页
    const store = DataStore.getInstance()
    const token = await store.getToken()
    if (!token) {
      router.replaceUrl({ url: `pages/${ROUTE_LOGIN}` })
      return
    }
    this.hasToken = true

    // 监听 401 未授权事件：HttpClient 检测到 401 后会广播此事件
    const context = getContext(this) as common.UIAbilityContext
    context.eventHub.on(EVENT_UNAUTHORIZED, () => {
      router.replaceUrl({ url: `pages/${ROUTE_LOGIN}` })
    })
  }

  // 各 Tab 占位构建器
  @Builder
  tabChat() {
    ChatPage()
  }

  @Builder
  tabTrips() {
    TripsPage()
  }

  @Builder
  tabDiscover() {
    DiscoverPage()
  }

  @Builder
  tabProfile() {
    ProfilePage()
  }

  @Builder
  placeholder(title: string, subtitle: string, hint: string) {
    Column() {
      // 页头
      Row() {
        Text(title)
          .fontSize(BrandFont.title)
          .fontWeight(FontWeight.Bold)
          .fontColor(BrandColor.ink)
        Blank()
        Text('爱游')
          .fontSize(BrandFont.caption)
          .fontColor(BrandColor.inkSecondary)
      }
      .width('100%')
      .padding({ left: BrandSpace.xl, right: BrandSpace.xl, top: BrandSpace.lg, bottom: BrandSpace.md })

      // 占位内容区
      Column() {
        Text(subtitle)
          .fontSize(BrandFont.hero)
          .fontWeight(FontWeight.Bold)
          .fontColor(BrandColor.primary)
          .margin({ bottom: BrandSpace.md })
        Text(hint)
          .fontSize(BrandFont.body)
          .fontColor(BrandColor.inkSecondary)
          .textAlign(TextAlign.Center)
      }
      .layoutWeight(1)
      .width('100%')
      .justifyContent(FlexAlign.Center)
      .alignItems(HorizontalAlign.Center)
    }
    .width('100%')
    .height('100%')
    .backgroundColor(BrandColor.bg)
  }

  // Tab 标签

  build() {
    if (this.hasToken) {
      Tabs({ barPosition: BarPosition.End, index: this.currentTab }) {
        TabContent() {
          this.tabChat()
        }
        .tabBar(this.tabItem('首页', 0))

        TabContent() {
          this.tabTrips()
        }
        .tabBar(this.tabItem('行程', 1))

        TabContent() {
          this.tabDiscover()
        }
        .tabBar(this.tabItem('发现', 2))

        TabContent() {
          this.tabProfile()
        }
        .tabBar(this.tabItem('我的', 3))
      }
      .barWidth('100%')
      .barHeight(56)
      .onChange((index: number) => {
        this.currentTab = index
      })
      .scrollMode(BarMode.Fixed)
      .width('100%')
      .height('100%')
    } else {
      // 未登录时空白，等待路由跳转
      Column()
        .width('100%')
        .height('100%')
        .backgroundColor(BrandColor.bg)
    }
  }

  // Tab 标签：纯文字 + 选中态主色
  @Builder
  tabItem(label: string, index: number) {
    Column() {
      Text(label)
        .fontSize(BrandFont.body)
        .fontWeight(this.currentTab === index ? FontWeight.Bold : FontWeight.Normal)
        .fontColor(this.currentTab === index ? BrandColor.primary : BrandColor.inkSecondary)
    }
    .width('100%')
    .height('100%')
    .justifyContent(FlexAlign.Center)
  }
}
