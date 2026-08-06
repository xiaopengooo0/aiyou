/**
 * 高德地图 JS SDK 2.0 懒加载 composable。
 *
 * 通过动态 <script> 注入加载 AMap SDK，保证全局只加载一次。
 * API Key 从 VITE_AMAP_KEY 环境变量读取。
 * 安全密钥从 VITE_AMAP_SECURITY_CODE 环境变量读取。
 */

/* eslint-disable @typescript-eslint/no-explicit-any */

import { ref } from 'vue'

type AMapConstructor = any

const AMAP_SCRIPT_ID = 'aiyou-amap-sdk'
const AMAP_LOAD_TIMEOUT_MS = 15_000
let loadPromise: Promise<AMapConstructor> | null = null

function injectScript(): Promise<AMapConstructor> {
  return new Promise((resolve, reject) => {
    if ((window as any).AMap) {
      resolve((window as any).AMap)
      return
    }

    const key = (import.meta.env.VITE_AMAP_KEY || '').trim()
    const securityCode = (import.meta.env.VITE_AMAP_SECURITY_CODE || '').trim()
    if (!key) {
      reject(new Error('缺少前端高德 JS API Key（VITE_AMAP_KEY），请配置 web/.env.local 后重启 Web'))
      return
    }

    if (!securityCode) {
      reject(new Error('缺少高德安全密钥（VITE_AMAP_SECURITY_CODE），请配置 web/.env.local 后重启 Web'))
      return
    }

    ;(window as any)._AMapSecurityConfig = {
      securityJsCode: securityCode,
    }

    // A previous failed attempt must not leave a stale script that prevents retry.
    document.getElementById(AMAP_SCRIPT_ID)?.remove()

    const script = document.createElement('script')
    script.id = AMAP_SCRIPT_ID
    script.src = `https://webapi.amap.com/maps?v=2.0&key=${key}&plugin=AMap.Scale,AMap.ToolBar,AMap.Driving`
    script.async = true
    let settled = false
    const finish = (callback: () => void) => {
      if (settled) return
      settled = true
      window.clearTimeout(timeoutId)
      callback()
    }
    const timeoutId = window.setTimeout(() => {
      script.remove()
      finish(() => reject(new Error('高德地图 SDK 加载超时，请检查网络、Key 类型和域名白名单')))
    }, AMAP_LOAD_TIMEOUT_MS)

    script.onload = () => {
      const AMap = (window as any).AMap
      if (AMap) {
        finish(() => resolve(AMap))
      } else {
        script.remove()
        finish(() => reject(new Error('高德地图 SDK 已响应，但未完成初始化，请检查 JS API Key 与安全密钥')))
      }
    }
    script.onerror = () => {
      script.remove()
      finish(() => reject(new Error('高德地图 SDK 请求失败，请检查网络、JS API Key 和域名白名单')))
    }
    document.head.appendChild(script)
  })
}

export function useAMap() {
  const isLoaded = ref(false)
  const loadError = ref<string | null>(null)

  function loadAMap(): Promise<AMapConstructor> {
    loadError.value = null
    if (!loadPromise) {
      loadPromise = injectScript().catch((err) => {
        // Allow a corrected local configuration or transient network failure to retry.
        loadPromise = null
        throw err
      })
    }
    return loadPromise.then((AMap) => {
      isLoaded.value = true
      return AMap
    }).catch((err) => {
      loadError.value = err.message || 'AMap load failed'
      throw err
    })
  }

  return { loadAMap, isLoaded, loadError }
}
