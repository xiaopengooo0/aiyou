// 爱游 — 本地数据持久化

import { preferences } from '@kit.ArkData'
import { STORAGE_TOKEN, STORAGE_REFRESH_TOKEN, STORAGE_USER_ID } from '../common/constants'

export class DataStore {
  private static instance: DataStore

  static getInstance(): DataStore {
    if (!DataStore.instance) {
      DataStore.instance = new DataStore()
    }
    return DataStore.instance
  }

  private async getPrefs(): Promise<preferences.Preferences> {
    const context = getContext(this)
    return preferences.getPreferences(context, 'app_storage')
  }

  async saveToken(accessToken: string, refreshToken: string): Promise<void> {
    const pref = await this.getPrefs()
    await pref.put(STORAGE_TOKEN, accessToken)
    await pref.put(STORAGE_REFRESH_TOKEN, refreshToken)
    await pref.flush()
  }

  async getToken(): Promise<string> {
    const pref = await this.getPrefs()
    return (await pref.get(STORAGE_TOKEN, '')) as string
  }

  async getRefreshToken(): Promise<string> {
    const pref = await this.getPrefs()
    return (await pref.get(STORAGE_REFRESH_TOKEN, '')) as string
  }

  async saveUserId(userId: string): Promise<void> {
    const pref = await this.getPrefs()
    await pref.put(STORAGE_USER_ID, userId)
    await pref.flush()
  }

  async getUserId(): Promise<string> {
    const pref = await this.getPrefs()
    return (await pref.get(STORAGE_USER_ID, '')) as string
  }

  async clearAll(): Promise<void> {
    const pref = await this.getPrefs()
    await pref.clear()
    await pref.flush()
  }
}
