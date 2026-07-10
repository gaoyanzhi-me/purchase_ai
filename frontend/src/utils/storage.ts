export const storage = {
  get<T = string>(key: string): T | null {
    try {
      const value = localStorage.getItem(key)
      if (value === null) return null
      return JSON.parse(value) as T
    } catch {
      return localStorage.getItem(key) as unknown as T
    }
  },
  set(key: string, value: unknown): void {
    try {
      localStorage.setItem(key, JSON.stringify(value))
    } catch (e) {
      console.error(`[storage] Failed to set ${key}:`, e)
    }
  },
  remove(key: string): void {
    try {
      localStorage.removeItem(key)
    } catch (e) {
      console.error(`[storage] Failed to remove ${key}:`, e)
    }
  },
  clear(): void {
    try {
      localStorage.clear()
    } catch (e) {
      console.error('[storage] Failed to clear:', e)
    }
  },
}
