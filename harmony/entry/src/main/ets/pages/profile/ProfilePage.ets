// 爱游 — 个人中心页
// 对齐 web/src/views/ProfileView.vue
// 用户卡 + 统计网格 + 车辆列表（增删）+ 驾驶偏好（编辑）+ 设置入口 + 退出登录

import { router } from '@kit.ArkUI'
import { ApiClient, RequestBody } from '../../service/ApiClient'
import { DataStore } from '../../service/DataStore'
import { UserInfo, VehicleInfo, UserPreferenceInfo, VehicleType, roadPreferenceLabel } from '../../model/Models'
import { StatGrid } from '../../components/StatGrid'
import { AppHeader } from '../../components/AppHeader'
import { BrandColor, BrandFont, BrandSpace, BrandRadius } from '../../common/theme'
import { maskPhone } from '../../common/utils'

// 车辆创建/更新请求体
interface VehicleRequest extends RequestBody {
  type: VehicleType
  brand?: string
  model?: string
  range_km?: number
  is_default?: boolean
}

// 偏好更新请求体
interface PreferenceRequest extends RequestBody {
  daily_max_distance?: number
  daily_max_drive_hours?: number
  road_preference?: string
}

// 路线偏好选项
const ROAD_PREFS: string[] = ['any', 'highway', 'scenic', 'avoid_highway']
// 车辆类型选项
const VEHICLE_TYPES: VehicleType[] = ['oil', 'electric', 'hybrid']

@Component
export struct ProfilePage {
  @State user: UserInfo = new UserInfo()
  @State vehicles: VehicleInfo[] = []
  @State preference: UserPreferenceInfo = new UserPreferenceInfo()
  @State tripCount: number = 0
  @State totalDistance: number = 0
  @State cityCount: number = 0
  @State loading: boolean = true

  // 车辆编辑半模态
  @State showVehicleSheet: boolean = false
  @State editingVehicleId: string = ''  // 空=新建
  @State vType: VehicleType = 'oil'
  @State vBrand: string = ''
  @State vModel: string = ''
  @State vRange: string = ''

  // 偏好编辑半模态
  @State showPrefSheet: boolean = false
  @State pMaxDistance: string = ''
  @State pMaxHours: string = ''
  @State pRoadPref: string = 'any'

  async aboutToAppear() {
    await this.loadAll()
  }

  private async loadAll(): Promise<void> {
    this.loading = true
    try {
      const [userRes, vehiclesRes, prefRes, tripsRes] = await Promise.all([
        ApiClient.getMe(),
        ApiClient.getVehicles(),
        ApiClient.getPreferences(),
        ApiClient.listTrips(),
      ])
      this.user = new UserInfo(userRes)

      const vItems = vehiclesRes['items'] as Object[]
      this.vehicles = vItems ? vItems.map((v) => new VehicleInfo(v as Record<string, Object>)) : []

      this.preference = new UserPreferenceInfo(prefRes)

      // 统计：行程数 + 总里程 + 到访城市（去重）
      const tItems = tripsRes['items'] as Object[]
      if (tItems) {
        const trips = tItems as Record<string, Object>[]
        this.tripCount = trips.length
        this.totalDistance = trips.reduce((sum, t) => sum + ((t['total_distance_km'] as number) || 0), 0)
        const cities = new Set<string>()
        trips.forEach((t) => {
          const dest = t['destination_name'] as string
          if (dest) cities.add(dest)
        })
        this.cityCount = cities.size
      }
    } catch (e) {
      // 忽略，保留默认值
    } finally {
      this.loading = false
    }
  }

  // ── 车辆编辑 ──
  private openAddVehicle(): void {
    this.editingVehicleId = ''
    this.vType = 'oil'
    this.vBrand = ''
    this.vModel = ''
    this.vRange = ''
    this.showVehicleSheet = true
  }

  private openEditVehicle(v: VehicleInfo): void {
    this.editingVehicleId = v.id
    this.vType = v.type
    this.vBrand = v.brand
    this.vModel = v.model
    this.vRange = v.rangeKm > 0 ? `${v.rangeKm}` : ''
    this.showVehicleSheet = true
  }

  private async saveVehicle(): Promise<void> {
    const req: VehicleRequest = {
      type: this.vType,
      brand: this.vBrand || undefined,
      model: this.vModel || undefined,
      range_km: this.vRange ? parseInt(this.vRange, 10) : undefined,
    }
    try {
      if (this.editingVehicleId) {
        await ApiClient.updateVehicle(this.editingVehicleId, req)
      } else {
        await ApiClient.createVehicle(req)
      }
      this.showVehicleSheet = false
      await this.refreshVehicles()
    } catch (e) {
      // 失败静默
    }
  }

  private async deleteVehicle(id: string): void {
    try {
      await ApiClient.deleteVehicle(id)
      await this.refreshVehicles()
    } catch (e) {
      // 忽略
    }
  }

  private async refreshVehicles(): Promise<void> {
    try {
      const res = await ApiClient.getVehicles()
      const items = res['items'] as Object[]
      this.vehicles = items ? items.map((v) => new VehicleInfo(v as Record<string, Object>)) : []
    } catch (e) {
      // 忽略
    }
  }

  // ── 偏好编辑 ──
  private openEditPref(): void {
    this.pMaxDistance = `${this.preference.dailyMaxDistance}`
    this.pMaxHours = `${this.preference.dailyMaxDriveHours}`
    this.pRoadPref = this.preference.roadPreference
    this.showPrefSheet = true
  }

  private async savePreference(): Promise<void> {
    const req: PreferenceRequest = {
      daily_max_distance: parseInt(this.pMaxDistance, 10) || 400,
      daily_max_drive_hours: parseFloat(this.pMaxHours) || 6,
      road_preference: this.pRoadPref,
    }
    try {
      await ApiClient.updatePreferences(req)
      this.preference.dailyMaxDistance = req.daily_max_distance!
      this.preference.dailyMaxDriveHours = req.daily_max_drive_hours!
      this.preference.roadPreference = req.road_preference!
      this.showPrefSheet = false
    } catch (e) {
      // 忽略
    }
  }

  // ── 退出登录 ──
  private async logout(): Promise<void> {
    const store = DataStore.getInstance()
    await store.clearAll()
    router.replaceUrl({ url: 'pages/LoginPage' })
  }

  build() {
    Column() {
      AppHeader({ title: '个人中心', showBack: false, actionText: '设置', onAction: () => {
        router.pushUrl({ url: 'pages/SettingsPage' })
      }})

      if (this.loading) {
        Column() {
          Text('加载中...')
            .fontSize(14)
            .fontColor(BrandColor.inkSecondary)
        }
        .layoutWeight(1)
        .width('100%')
        .justifyContent(FlexAlign.Center)
      } else {
        Scroll() {
          Column({ space: BrandSpace.lg }) {
            // 用户卡
            this.userCard()
            // 统计网格
            StatGrid({
              tripCount: this.tripCount,
              totalDistance: this.totalDistance,
              cityCount: this.cityCount,
              vehicleCount: this.vehicles.length,
            })
            // 车辆管理
            this.vehicleSection()
            // 驾驶偏好
            this.preferenceSection()
          }
          .width('100%')
          .padding({ left: BrandSpace.lg, right: BrandSpace.lg, top: BrandSpace.md, bottom: BrandSpace.xxl })
        }
        .layoutWeight(1)
        .scrollBar(BarState.Off)
      }
    }
    .width('100%')
    .height('100%')
    .backgroundColor(BrandColor.bg)
    .bindSheet($$this.showVehicleSheet, this.vehicleSheet())
    .bindSheet($$this.showPrefSheet, this.preferenceSheet())
  }

  @Builder
  userCard() {
    Row({ space: BrandSpace.md }) {
      // 头像圆（首字母）
      Column() {
        Text(this.avatarLetter())
          .fontSize(24)
          .fontWeight(FontWeight.Bold)
          .fontColor('#FFFFFF')
      }
      .width(56)
      .height(56)
      .borderRadius(999)
      .backgroundColor(BrandColor.primary)
      .justifyContent(FlexAlign.Center)
      .alignItems(HorizontalAlign.Center)

      Column({ space: 4 }) {
        Text(this.user.nickname || '未设置昵称')
          .fontSize(BrandFont.title)
          .fontWeight(FontWeight.Bold)
          .fontColor(BrandColor.ink)
        Text(maskPhone(this.user.phone))
          .fontSize(BrandFont.caption)
          .fontColor(BrandColor.inkSecondary)
      }
      .alignItems(HorizontalAlign.Start)
      .layoutWeight(1)
    }
    .width('100%')
    .padding(BrandSpace.lg)
    .backgroundColor(BrandColor.surface)
    .borderRadius(BrandRadius.lg)
  }

  @Builder
  vehicleSection() {
    Column({ space: BrandSpace.sm }) {
      // 标题行
      Row() {
        Text('车辆管理')
          .fontSize(BrandFont.title)
          .fontWeight(FontWeight.Bold)
          .fontColor(BrandColor.ink)
        Blank()
        Text('+ 添加')
          .fontSize(BrandFont.caption)
          .fontColor(BrandColor.primary)
          .onClick(() => { this.openAddVehicle() })
      }
      .width('100%')

      if (this.vehicles.length === 0) {
        Text('还没有添加车辆，添加后可获得更精准的行程规划')
          .fontSize(BrandFont.caption)
          .fontColor(BrandColor.inkSecondary)
          .padding(BrandSpace.lg)
          .backgroundColor(BrandColor.surface)
          .borderRadius(BrandRadius.md)
          .width('100%')
          .textAlign(TextAlign.Center)
      } else {
        ForEach(this.vehicles, (v: VehicleInfo) => {
          this.vehicleItem(v)
        }, (v: VehicleInfo) => v.id)
      }
    }
    .width('100%')
    .alignItems(HorizontalAlign.Start)
  }

  @Builder
  vehicleItem(v: VehicleInfo) {
    Row({ space: BrandSpace.sm }) {
      Column({ space: 2 }) {
        Row({ space: BrandSpace.xs }) {
          Text(v.displayName())
            .fontSize(BrandFont.body)
            .fontWeight(FontWeight.Medium)
            .fontColor(BrandColor.ink)
          if (v.isDefault) {
            Text('默认')
              .fontSize(10)
              .fontColor('#FFFFFF')
              .padding({ left: 4, right: 4, top: 1, bottom: 1 })
              .backgroundColor(BrandColor.secondary)
              .borderRadius(3)
          }
        }
        Row({ space: BrandSpace.md }) {
          Text(v.typeLabel())
            .fontSize(BrandFont.micro)
            .fontColor(BrandColor.inkSecondary)
          if (v.rangeKm > 0) {
            Text(`续航 ${v.rangeKm}km`)
              .fontSize(BrandFont.micro)
              .fontColor(BrandColor.inkSecondary)
          }
        }
      }
      .alignItems(HorizontalAlign.Start)
      .layoutWeight(1)

      // 编辑/删除
      Text('编辑')
        .fontSize(BrandFont.micro)
        .fontColor(BrandColor.primary)
        .onClick(() => { this.openEditVehicle(v) })
      Text('删除')
        .fontSize(BrandFont.micro)
        .fontColor(BrandColor.danger)
        .onClick(() => { this.deleteVehicle(v.id) })
    }
    .width('100%')
    .padding(BrandSpace.md)
    .backgroundColor(BrandColor.surface)
    .borderRadius(BrandRadius.md)
  }

  @Builder
  preferenceSection() {
    Column({ space: BrandSpace.sm }) {
      Text('驾驶偏好')
        .fontSize(BrandFont.title)
        .fontWeight(FontWeight.Bold)
        .fontColor(BrandColor.ink)
        .width('100%')

      Column({ space: 0 }) {
        this.prefRow('每日里程上限', `${this.preference.dailyMaxDistance} km`)
        this.prefRow('每日驾驶时长', `${this.preference.dailyMaxDriveHours} 小时`)
        this.prefRow('路线偏好', roadPreferenceLabel(this.preference.roadPreference))
      }
      .width('100%')
      .backgroundColor(BrandColor.surface)
      .borderRadius(BrandRadius.md)
      .onClick(() => { this.openEditPref() })
    }
    .width('100%')
    .alignItems(HorizontalAlign.Start)
  }

  @Builder
  prefRow(label: string, value: string) {
    Row() {
      Text(label)
        .fontSize(BrandFont.body)
        .fontColor(BrandColor.ink)
      Blank()
      Text(value)
        .fontSize(BrandFont.caption)
        .fontColor(BrandColor.inkSecondary)
    }
    .width('100%')
    .padding({ left: BrandSpace.md, right: BrandSpace.md, top: BrandSpace.md, bottom: BrandSpace.md })
    .border({ bottom: { width: 0.5, color: BrandColor.divider } })
  }

  // ── 车辆编辑半模态 ──
  @Builder
  vehicleSheet() {
    Column({ space: BrandSpace.md }) {
      Text(this.editingVehicleId ? '编辑车辆' : '添加车辆')
        .fontSize(BrandFont.title)
        .fontWeight(FontWeight.Bold)
        .fontColor(BrandColor.ink)
        .width('100%')

      // 类型选择
      Text('车辆类型')
        .fontSize(BrandFont.caption)
        .fontColor(BrandColor.inkSecondary)
        .width('100%')
      Row({ space: BrandSpace.sm }) {
        ForEach(VEHICLE_TYPES, (t: VehicleType) => {
          Text(this.vehicleTypeLabel(t))
            .fontSize(BrandFont.body)
            .fontColor(this.vType === t ? '#FFFFFF' : BrandColor.ink)
            .padding({ left: BrandSpace.md, right: BrandSpace.md, top: BrandSpace.sm, bottom: BrandSpace.sm })
            .backgroundColor(this.vType === t ? BrandColor.primary : BrandColor.surface)
            .borderRadius(BrandRadius.pill)
            .border({ width: 1, color: this.vType === t ? BrandColor.primary : BrandColor.divider })
            .onClick(() => { this.vType = t })
        }, (t: VehicleType) => t)
      }
      .width('100%')

      this.sheetInput('品牌', this.vBrand, '如：丰田', (v) => { this.vBrand = v })
      this.sheetInput('型号', this.vModel, '如：汉兰达', (v) => { this.vModel = v })
      this.sheetInput('续航里程(km)', this.vRange, '如：500', (v) => { this.vRange = v })

      Row({ space: BrandSpace.md }) {
        Button('取消')
          .type(ButtonType.Capsule)
          .layoutWeight(1)
          .backgroundColor(BrandColor.inputBg)
          .fontColor(BrandColor.inkSecondary)
          .onClick(() => { this.showVehicleSheet = false })
        Button('保存')
          .type(ButtonType.Capsule)
          .layoutWeight(1)
          .backgroundColor(BrandColor.primary)
          .fontColor('#FFFFFF')
          .onClick(() => { this.saveVehicle() })
      }
      .width('100%')
      .margin({ top: BrandSpace.md })
    }
    .width('100%')
    .padding(BrandSpace.xl)
    .backgroundColor(BrandColor.bg)
  }

  // ── 偏好编辑半模态 ──
  @Builder
  preferenceSheet() {
    Column({ space: BrandSpace.md }) {
      Text('编辑驾驶偏好')
        .fontSize(BrandFont.title)
        .fontWeight(FontWeight.Bold)
        .fontColor(BrandColor.ink)
        .width('100%')

      this.sheetInput('每日里程上限(km)', this.pMaxDistance, '100-1000', (v) => { this.pMaxDistance = v })
      this.sheetInput('每日驾驶时长(小时)', this.pMaxHours, '1-16', (v) => { this.pMaxHours = v })

      Text('路线偏好')
        .fontSize(BrandFont.caption)
        .fontColor(BrandColor.inkSecondary)
        .width('100%')
      Column({ space: BrandSpace.xs }) {
        ForEach(ROAD_PREFS, (p: string) => {
          Row() {
            Text(roadPreferenceLabel(p))
              .fontSize(BrandFont.body)
              .fontColor(this.pRoadPref === p ? BrandColor.primary : BrandColor.ink)
              .layoutWeight(1)
            if (this.pRoadPref === p) {
              Text('✓')
                .fontSize(16)
                .fontColor(BrandColor.primary)
            }
          }
          .width('100%')
          .padding(BrandSpace.md)
          .backgroundColor(this.pRoadPref === p ? BrandColor.inputBg : BrandColor.surface)
          .borderRadius(BrandRadius.md)
          .onClick(() => { this.pRoadPref = p })
        }, (p: string) => p)
      }
      .width('100%')

      Row({ space: BrandSpace.md }) {
        Button('取消')
          .type(ButtonType.Capsule)
          .layoutWeight(1)
          .backgroundColor(BrandColor.inputBg)
          .fontColor(BrandColor.inkSecondary)
          .onClick(() => { this.showPrefSheet = false })
        Button('保存')
          .type(ButtonType.Capsule)
          .layoutWeight(1)
          .backgroundColor(BrandColor.primary)
          .fontColor('#FFFFFF')
          .onClick(() => { this.savePreference() })
      }
      .width('100%')
      .margin({ top: BrandSpace.md })
    }
    .width('100%')
    .padding(BrandSpace.xl)
    .backgroundColor(BrandColor.bg)
  }

  @Builder
  sheetInput(label: string, value: string, placeholder: string, onChange: (v: string) => void) {
    Column({ space: 4 }) {
      Text(label)
        .fontSize(BrandFont.caption)
        .fontColor(BrandColor.inkSecondary)
      TextInput({ placeholder: placeholder, text: value })
        .fontSize(BrandFont.body)
        .backgroundColor(BrandColor.surface)
        .borderRadius(BrandRadius.md)
        .onChange((v: string) => onChange(v))
    }
    .width('100%')
    .alignItems(HorizontalAlign.Start)
  }

  private avatarLetter(): string {
    const name = this.user.nickname || '游'
    return name.charAt(0).toUpperCase()
  }

  private vehicleTypeLabel(t: VehicleType): string {
    switch (t) {
      case 'oil': return '燃油车'
      case 'electric': return '电动车'
      case 'hybrid': return '混动车'
      default: return t
    }
  }
}
