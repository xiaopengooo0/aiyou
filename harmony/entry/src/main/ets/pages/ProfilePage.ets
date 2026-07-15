// 爱游 — 个人中心页

import { UserInfo } from '../model/Models'
import { ApiClient } from '../service/ApiClient'
import { DataStore } from '../service/DataStore'
import { maskPhone } from '../common/utils'

@Entry
@Component
struct ProfilePage {
  @State user: UserInfo = new UserInfo()
  @State vehicleCount: number = 0

  async aboutToAppear() {
    try {
      const result = await ApiClient.getMe()
      this.user = new UserInfo(result)
      const vehicles = await ApiClient.getVehicles()
      const items = vehicles['items'] as Record<string, Object>[]
      this.vehicleCount = items ? items.length : 0
    } catch (e) {
      console.error('Failed to load profile:', e)
    }
  }

  build() {
    Column() {
      // 顶部导航
      Row() {
        Text('< 返回')
          .fontSize(16)
          .fontColor('#1890ff')
          .onClick(() => this.getUIContext().getRouter().back())
        Text('个人中心')
          .fontSize(18)
          .fontWeight(FontWeight.Bold)
          .layoutWeight(1)
          .textAlign(TextAlign.Center)
        Text('')
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 12, bottom: 12 })

      Divider()

      Scroll() {
        Column({ space: 12 }) {
          // 用户信息卡片
          Column() {
            Text(this.user.nickname || '未设置昵称')
              .fontSize(18)
              .fontWeight(FontWeight.Bold)
            Text(maskPhone(this.user.phone))
              .fontSize(14)
              .fontColor('#666')
              .margin({ top: 4 })
          }
          .width('100%')
          .padding(24)
          .backgroundColor('#fff')
          .borderRadius(8)
          .alignItems(HorizontalAlign.Center)

          // 车辆管理
          Row() {
            Text('车辆管理').fontSize(16).layoutWeight(1)
            Text(`${this.vehicleCount} 辆`).fontSize(14).fontColor('#999')
            Text(' >').fontSize(14).fontColor('#ccc')
          }
          .width('100%')
          .padding(16)
          .backgroundColor('#fff')
          .borderRadius(8)
          .onClick(() => {
            // TODO: 跳转车辆管理页
          })

          // 驾驶偏好
          Row() {
            Text('驾驶偏好').fontSize(16).layoutWeight(1)
            Text(' >').fontSize(14).fontColor('#ccc')
          }
          .width('100%')
          .padding(16)
          .backgroundColor('#fff')
          .borderRadius(8)
          .onClick(() => {
            // TODO: 跳转偏好设置页
          })

          // 退出登录
          Button('退出登录')
            .type(ButtonType.Capsule)
            .backgroundColor('#ff4d4f')
            .fontColor('#fff')
            .width('100%')
            .margin({ top: 24 })
            .onClick(async () => {
              const store = DataStore.getInstance()
              await store.clearAll()
              this.getUIContext().getRouter().replaceUrl({ url: 'pages/LoginPage' })
            })
        }
        .padding(16)
      }
      .layoutWeight(1)
    }
    .height('100%')
    .width('100%')
    .backgroundColor('#f5f5f5')
  }
}
