// 爱游 — 登录页

import { ApiClient } from '../service/ApiClient'
import { DataStore } from '../service/DataStore'

@Entry
@Component
struct LoginPage {
  @State phone: string = ''
  @State code: string = ''
  @State countdown: number = 0
  @State isLoading: boolean = false

  async sendCode() {
    if (!this.phone || this.phone.length !== 11) return
    try {
      await ApiClient.sendSms(this.phone)
      this.countdown = 60
      const timer = setInterval(() => {
        this.countdown--
        if (this.countdown <= 0) {
          clearInterval(timer)
        }
      }, 1000)
    } catch (e) {
      console.error('Failed to send SMS:', e)
    }
  }

  async login() {
    if (!this.phone || !this.code) return
    this.isLoading = true
    try {
      const result = await ApiClient.login(this.phone, this.code)
      const accessToken = result['access_token'] as string
      const refreshToken = result['refresh_token'] as string

      const store = DataStore.getInstance()
      await store.saveToken(accessToken, refreshToken)

      this.getUIContext().getRouter().replaceUrl({ url: 'pages/Index' })
    } catch (e) {
      console.error('Login failed:', e)
    } finally {
      this.isLoading = false
    }
  }

  build() {
    Column() {
      Column() {
        Text('爱游')
          .fontSize(32)
          .fontWeight(FontWeight.Bold)
          .margin({ bottom: 8 })
        Text('自驾出行 AI 助手')
          .fontSize(16)
          .fontColor('#666')
      }
      .margin({ top: 120, bottom: 48 })

      Column({ space: 16 }) {
        TextInput({ placeholder: '请输入手机号' })
          .type(InputType.PhoneNumber)
          .maxLength(11)
          .onChange((value: string) => { this.phone = value })

        Row() {
          TextInput({ placeholder: '请输入验证码' })
            .type(InputType.Number)
            .maxLength(6)
            .layoutWeight(1)
            .onChange((value: string) => { this.code = value })

          Button(this.countdown > 0 ? `${this.countdown}s` : '获取验证码')
            .type(ButtonType.Capsule)
            .enabled(this.countdown <= 0)
            .width(120)
            .margin({ left: 8 })
            .onClick(() => this.sendCode())
        }

        Button('登录')
          .type(ButtonType.Capsule)
          .width('100%')
          .backgroundColor('#1890ff')
          .enabled(!this.isLoading)
          .onClick(() => this.login())
      }
      .padding({ left: 32, right: 32 })
    }
    .height('100%')
    .width('100%')
    .backgroundColor('#fff')
  }
}
