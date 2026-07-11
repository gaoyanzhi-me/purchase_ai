import { defineStore } from 'pinia'
import { ref } from 'vue'
import { getRequirementHistoryApi } from '@/api/requirement'
import type { RequirementHistoryItem } from '@/api/requirement'
import { listSessionsApi } from '@/api/session'
import type { ChatSession } from '@/types/chat'

export const useRequirementStore = defineStore('requirement', () => {
  const currentSessionId = ref('')
  const historyList = ref<RequirementHistoryItem[]>([])
  const historyLoading = ref(false)

  async function loadHistory() {
    historyLoading.value = true
    try {
      const res = await getRequirementHistoryApi(1, 50)
      historyList.value = (res as any)?.items || []
    } catch (e) {
      console.error('加载历史列表失败:', e)
    } finally {
      historyLoading.value = false
    }
  }

  function setCurrentSessionId(id: string) {
    currentSessionId.value = id
  }

  return {
    currentSessionId,
    historyList,
    historyLoading,
    loadHistory,
    setCurrentSessionId,
  }
})
