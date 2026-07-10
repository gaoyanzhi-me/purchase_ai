import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const useAppStore = defineStore('app', () => {
  const sidebarCollapsed = ref(false)
  const sessionListCollapsed = ref(false)
  const globalLoading = ref(false)
  const globalError = ref<string | null>(null)
  const isOnline = ref(navigator.onLine)
  const appTitle = ref(import.meta.env.VITE_APP_TITLE || '采购智能 AI Agent 平台')

  const sidebarWidth = computed(() => sidebarCollapsed.value ? '64px' : '260px')
  const sessionListWidth = computed(() => sessionListCollapsed.value ? '0px' : '280px')
  const hasGlobalError = computed(() => globalError.value !== null)

  function toggleSidebar() {
    sidebarCollapsed.value = !sidebarCollapsed.value
  }

  function toggleSessionList() {
    sessionListCollapsed.value = !sessionListCollapsed.value
  }

  function setSessionListCollapsed(collapsed: boolean) {
    sessionListCollapsed.value = collapsed
  }

  function setGlobalLoading(loading: boolean) {
    globalLoading.value = loading
  }

  function setGlobalError(error: string | null) {
    globalError.value = error
  }

  function clearGlobalError() {
    globalError.value = null
  }

  function initNetworkListener() {
    window.addEventListener('online', () => { isOnline.value = true })
    window.addEventListener('offline', () => { isOnline.value = false })
  }

  return {
    sidebarCollapsed, sessionListCollapsed, globalLoading, globalError, isOnline, appTitle,
    sidebarWidth, sessionListWidth, hasGlobalError,
    toggleSidebar, toggleSessionList, setSessionListCollapsed,
    setGlobalLoading, setGlobalError, clearGlobalError, initNetworkListener,
  }
})
