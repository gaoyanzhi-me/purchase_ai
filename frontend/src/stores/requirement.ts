import { defineStore } from 'pinia'
import { ref } from 'vue'
import { listSessionsApi } from '@/api/session'
import type { ChatSession } from '@/types/chat'

/** 历史面板展示用的统一接口 */
export interface HistoryPanelItem {
  session_id: string
  title: string
  locked: boolean
  created_at: string
  updated_at: string
}

export const useRequirementStore = defineStore('requirement', () => {
  const currentSessionId = ref('')
  const historyList = ref<HistoryPanelItem[]>([])
  const historyLoading = ref(false)

  async function loadHistory() {
    historyLoading.value = true
    try {
      const res = await listSessionsApi(1, 50, 'requirement')
      historyList.value = (res.items || []).map((s: ChatSession) => ({
        session_id: s.session_id,
        title: s.title || '需求分析',
        locked: false, // 具体锁定状态在加载会话详情时确定
        created_at: s.created_at || '',
        updated_at: s.updated_at || s.last_message_at || '',
      }))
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
