/**
 * 高德地图 JS SDK 2.0 懒加载 composable。
 *
 * 通过动态 <script> 注入加载 AMap SDK，保证全局只加载一次。
 * API Key 从 VITE_AMAP_KEY 环境变量读取。
 * 安全密钥从 VITE_AMAP_SECURITY_CODE 环境变量读取。
 */

/* eslint-disable @typescript-eslint/no-explicit-any */

type AMapConstructor = any

let loadPromise: Promise<AMapConstructor> | null = null

function injectScript(): Promise<AMapConstructor> {
  return new Promise((resolve, reject) => {
    if ((window as any).AMap) {
      resolve((window as any).AMap)
      return
    }

    const key = import.meta.env.VITE_AMAP_KEY || ''
    const securityCode = import.meta.env.VITE_AMAP_SECURITY_CODE || ''
    if (!key) {
      reject(new Error('VITE_AMAP_KEY is not configured'))
      return
    }

    if (!securityCode) {
      reject(new Error('VITE_AMAP_SECURITY_CODE is not configured'))
      return
    }

    ;(window as any)._AMapSecurityConfig = {
      securityJsCode: securityCode,
    }

    const script = document.createElement('script')
    script.src = `https://webapi.amap.com/maps?v=2.0&key=${key}&plugin=AMap.Scale,AMap.ToolBar,AMap.Driving`
    script.async = true
    script.onload = () => {
      const AMap = (window as any).AMap
      if (AMap) {
        resolve(AMap)
      } else {
        reject(new Error('AMap global not found after script load'))
      }
    }
    script.onerror = () => reject(new Error('Failed to load AMap SDK script'))
    document.head.appendChild(script)
  })
}

export function useAMap() {
  const isLoaded = ref(false)
  const loadError = ref<string | null>(null)

  function loadAMap(): Promise<AMapConstructor> {
    if (!loadPromise) {
      loadPromise = injectScript()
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

// 需要 vue ref
import { ref } from 'vue'
