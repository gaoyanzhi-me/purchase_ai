import { defineStore } from 'pinia'
import { ref } from 'vue'
import { listSessionsApi } from '@/api/session'

/** 历史面板展示用的统一接口 */
export interface SupplierHistoryItem {
  session_id: string
  title: string
  locked: boolean
  created_at: string
  updated_at: string
}

export const useSupplierStore = defineStore('supplier', () => {
  const currentSessionId = ref('')
  const historyList = ref<SupplierHistoryItem[]>([])
  const historyLoading = ref(false)

  async function loadHistory() {
    historyLoading.value = true
    try {
      const res = await listSessionsApi(1, 50, 'supplier')
      historyList.value = (res.items || []).map((s: any) => ({
        session_id: s.session_id,
        title: s.title || '供应商评估',
        locked: false,
        created_at: s.created_at || '',
        updated_at: s.updated_at || s.last_message_at || '',
      }))
    } catch (e) {
      console.error('加载供应商评估历史失败:', e)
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
