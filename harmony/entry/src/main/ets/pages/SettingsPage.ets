// 爱游 — 设置页

@Entry
@Component
struct SettingsPage {
  build() {
    Column() {
      Row() {
        Text('< 返回')
          .fontSize(16)
          .fontColor('#1890ff')
          .onClick(() => this.getUIContext().getRouter().back())
        Text('设置')
          .fontSize(18)
          .fontWeight(FontWeight.Bold)
          .layoutWeight(1)
          .textAlign(TextAlign.Center)
        Text('')
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 12, bottom: 12 })

      Divider()

      Column({ space: 12 }) {
        Row() {
          Text('关于爱游').fontSize(16).layoutWeight(1)
          Text('v1.0.0').fontSize(14).fontColor('#999')
        }
        .width('100%')
        .padding(16)
        .backgroundColor('#fff')
        .borderRadius(8)
      }
      .padding(16)
    }
    .height('100%')
    .width('100%')
    .backgroundColor('#f5f5f5')
  }
}
