import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { ChatMessage, ChatSession, IntentType, ToolCallInfo, GraphNodeInfo, RecentMemory } from '@/types/chat'

export const useChatStore = defineStore('chat', () => {
  const currentSessionId = ref<string>('')
  const sessions = ref<ChatSession[]>([])
  const messages = ref<ChatMessage[]>([])
  const isStreaming = ref(false)
  const streamingContent = ref('')
  const currentIntent = ref<IntentType | null>(null)
  const businessData = ref<Record<string, unknown>>({})
  const toolCalls = ref<ToolCallInfo[]>([])
  const graphNodes = ref<GraphNodeInfo[]>([])
  const inputMessage = ref('')
  const attachments = ref<string[]>([])
  const recentMemories = ref<RecentMemory[]>([])

  const canSend = computed(() => inputMessage.value.trim().length > 0 && !isStreaming.value)
  const messageCount = computed(() => messages.value.length)
  const isConversationEmpty = computed(() => messages.value.length === 0)

  function sendUserMessage(content: string): ChatMessage {
    const msg: ChatMessage = {
      id: generateId(),
      role: 'user',
      content,
      timestamp: Date.now(),
    }
    messages.value.push(msg)
    inputMessage.value = ''
    return msg
  }

  function createAssistantPlaceholder(): ChatMessage {
    const msg: ChatMessage = {
      id: generateId(),
      role: 'assistant',
      content: '',
      timestamp: Date.now(),
    }
    messages.value.push(msg)
    return msg
  }

  function startStreaming() {
    isStreaming.value = true
    streamingContent.value = ''
    toolCalls.value = []
    graphNodes.value = []
  }

  function appendStreamingContent(content: string) {
    streamingContent.value += content
    const msgs = messages.value
    if (msgs.length > 0 && msgs[msgs.length - 1].role === 'assistant') {
      msgs[msgs.length - 1].content += content
    }
  }

  function handleSSEEvent(eventType: string, data: Record<string, unknown>) {
    switch (eventType) {
      case 'token':
        appendStreamingContent(data.content as string || '')
        break
      case 'session':
        if (data.session_id) {
          currentSessionId.value = data.session_id as string
        }
        break
      case 'intent':
        currentIntent.value = (data.intent as IntentType) || 'unknown'
        break
      case 'tool_call':
        toolCalls.value.push({
          tool: data.tool as string,
          params: data.params as Record<string, unknown> || {},
          status: 'running',
        })
        break
      case 'tool_result':
        if (toolCalls.value.length > 0) {
          const last = toolCalls.value[toolCalls.value.length - 1]
          last.result = data.result as Record<string, unknown>
          last.status = 'completed'
        }
        break
      case 'node_start':
        graphNodes.value.push({
          node: data.node as string,
          status: 'started',
        })
        break
      case 'node_end':
        graphNodes.value.push({
          node: data.node as string,
          status: 'completed',
        })
        break
      case 'report_file':
        // PDF report generated
        break
      case 'memory_context':
        if (data.memories && Array.isArray(data.memories)) {
          recentMemories.value = data.memories as RecentMemory[]
        }
        break
      case 'error':
        console.error('[Chat Error]', data.message)
        break
      case 'done':
        finalizeStreaming(data)
        break
    }
  }

  function finalizeStreaming(data: Record<string, unknown>) {
    isStreaming.value = false
    if (data.intent) {
      currentIntent.value = data.intent as IntentType
    }
  }

  function setIntent(intent: IntentType) {
    currentIntent.value = intent
  }

  function setBusinessData(data: Record<string, unknown>) {
    businessData.value = data
  }

  function createNewSession(title?: string) {
    currentSessionId.value = ''
    messages.value = []
    isStreaming.value = false
    streamingContent.value = ''
    currentIntent.value = null
    businessData.value = {}
    toolCalls.value = []
    graphNodes.value = []
    recentMemories.value = []
  }

  function switchSession(sessionId: string) {
    currentSessionId.value = sessionId
    // Messages will be loaded when the session page activates
  }

  function clearMessages() {
    messages.value = []
  }

  function loadMessages(msgs: ChatMessage[]) {
    messages.value = msgs
  }

  return {
    currentSessionId, sessions, messages, isStreaming, streamingContent,
    currentIntent, businessData, toolCalls, graphNodes, inputMessage, attachments,
    recentMemories, canSend, messageCount, isConversationEmpty,
    sendUserMessage, createAssistantPlaceholder, startStreaming, appendStreamingContent,
    handleSSEEvent, finalizeStreaming, setIntent, setBusinessData,
    createNewSession, switchSession, clearMessages, loadMessages,
  }
})

function generateId(): string {
  return Date.now().toString(36) + Math.random().toString(36).substring(2, 9)
}
