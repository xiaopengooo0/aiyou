# 鸿蒙端高德地图 SDK 集成指南

> 本文档说明如何在鸿蒙端集成高德 HarmonyOS 地图 SDK，替换当前的 `RoutePreview` 示意占位组件。
> 当前进度：`RoutePreview` 已作为占位组件接入 `TripDetailPage`，展示起→终 + 节点数 + 距离，但不含真实地图。

## 一、为什么需要地图

web 端 `TripDetailView` 通过 `useAMap.ts`（高德 JS SDK 2.0）实现：
- 行程路线轨迹绘制（polyline）
- 每日节点标记（起点/终点/POI）
- 地图 ↔ 时间线联动（点击日历高亮地图节点）
- 每日色环图例

鸿蒙端要达到同等体验，需引入高德 HarmonyOS 原生 SDK。

## 二、集成步骤

### 1. 申请高德 Key

1. 登录 [高德开放平台](https://lbs.amap.com/)
2. 创建应用 → 添加 Key → 平台选择"鸿蒙"
3. 获取 `API Key`（鸿蒙端用 SHA1+包名鉴权，不是域名）

### 2. 配置签名 SHA1

鸿蒙端 Key 鉴权需要应用的签名 SHA1 指纹：
```bash
# 在项目根目录执行
keytool -list -v -keystore .husk/debug.p12 -storepass 123456
# 复制 SHA1 指纹填入高德控制台
```

### 3. 添加 SDK 依赖

在 `harmony/entry/oh-package.json5` 添加：
```json5
{
  "dependencies": {
    "@amap/amap_lbs_map3d": "1.0.0"  // 高德 3D 地图
  }
}
```

### 4. 配置权限

在 `harmony/entry/src/main/module.json5` 添加：
```json5
{
  "module": {
    "requestPermissions": [
      {
        "name": "ohos.permission.INTERNET",
        "reason": "$string:reason_internet",
        "usedScene": { "abilities": ["EntryAbility"], "when": "inuse" }
      },
      {
        "name": "ohos.permission.LOCATION",
        "reason": "$string:reason_location",
        "usedScene": { "abilities": ["EntryAbility"], "when": "inuse" }
      }
    ]
  }
}
```

### 5. 创建地图组件

新建 `components/TripMap.ets`，替换 `RoutePreview`：

```typescript
import { MapView, MapOptions, Marker, Polyline } from '@amap/amap_lbs_map3d'

@Component
export struct TripMap {
  originLat: number = 0
  originLng: number = 0
  destLat: number = 0
  destLng: number = 0
  // 每日节点坐标数组
  dayPoints: { lat: number, lng: number, color: string }[] = []
  // 路线 polyline 坐标
  polyline: { lat: number, lng: number }[] = []

  build() {
    Column() {
      MapView({
        options: {
          center: { lat: this.originLat, lng: this.originLng },
          zoom: 7,
        }
      }) {
        // 起点 Marker
        Marker({ position: { lat: this.originLat, lng: this.originLng } })
        // 终点 Marker
        Marker({ position: { lat: this.destLat, lng: this.destLng } })
        // 每日节点 Marker（DAY_COLORS）
        ForEach(this.dayPoints, (point) => {
          Marker({
            position: { lat: point.lat, lng: point.lng },
            iconColor: point.color
          })
        })
        // 路线轨迹
        Polyline({ points: this.polyline, color: '#234C5A', width: 4 })
      }
      .width('100%')
      .height(300)
    }
  }
}
```

### 6. 在 TripDetailPage 替换 RoutePreview

```typescript
// 替换前
RoutePreview({
  origin: this.trip!.originName,
  destination: this.trip!.destinationName,
  ...
})

// 替换后
TripMap({
  originLat: this.trip!.originLat,  // 需扩展 TripInfo model
  originLng: this.trip!.originLng,
  destLat: this.trip!.destinationLat,
  destLng: this.trip!.destinationLng,
  dayPoints: this.collectDayPoints(),  // 从 days[].segments 提取坐标
  polyline: this.collectPolyline(),    // 从 segments[].route_polyline 解码
})
```

### 7. 扩展数据模型

`TripInfo` / `TripSegmentInfo` 已含 lat/lng 字段（批次 2 补全）。
polyline 解码：高德 polyline 是编码字符串，需用 SDK 提供的 `decodePolyline()` 方法。

## 三、map ↔ 时间线联动

web 端点击日历 D1/D2 会高亮地图对应节点。鸿蒙端实现：

1. `TripMap` 暴露 `onMarkerClick(dayIndex: number)` 回调；
2. `TripDetailPage` 监听该回调，滚动时间线到对应 Day 卡片；
3. 反向：点击 Day 卡片 → 调用 `mapView.animateTo(coordinate)` 移动地图中心。

## 四、成本与注意事项

| 项 | 说明 |
|---|---|
| SDK 体积 | 高德 3D 地图 SDK 约 8-12 MB，会显著增加包体 |
| 鉴权 | 鸿蒙端用 SHA1+包名，与 Android/JS 不同；调试和发布签名 SHA1 不同需分别配 Key |
| 离线地图 | 高德鸿蒙 SDK 不支持离线包，弱网环境下地图不可用 |
| 性能 | 地图渲染在低端设备可能卡顿，建议 `height` 固定而非 `layoutWeight` |

## 五、替代方案：华为 Map Kit

如果不想引入高德 SDK，可用 HarmonyOS 原生的华为 Map Kit（`@ohos.map`）：
- 优点：无第三方依赖，系统级集成，包体小；
- 缺点：海外数据覆盖弱，与 web 端高德数据源不一致（POI/路线结果可能不同）。

建议：**优先高德**（与 web 端数据一致性），华为 Map Kit 作为备选。

## 六、当前状态与决策

- **现状**：`RoutePreview` 占位组件已接入，展示静态示意图，**不含真实地图**。
- **决策**：高德 SDK 集成作为独立技术任务，不阻塞鸿蒙端主流程。
- **优先级**：地图是"锦上添花"功能，行程详情页的核心信息（时间线 + POI + 路书）已完整。地图可在用户反馈需要"可视化路线"时再集成。
