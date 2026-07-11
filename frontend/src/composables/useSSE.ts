import { ref, onUnmounted } from 'vue'

type SSEConnectionState = 'idle' | 'connecting' | 'connected' | 'error' | 'disconnected'

export function useSSE() {
  const isStreaming = ref(false)
  const content = ref('')
  const error = ref<string | null>(null)
  const connectionState = ref<SSEConnectionState>('idle')

  let abortController: AbortController | null = null
  const eventHandlers = new Map<string, Array<(data: Record<string, unknown>) => void>>()

  /**
   * Register a custom handler for a specific SSE event type
   */
  function on(eventType: string, handler: (data: Record<string, unknown>) => void) {
    if (!eventHandlers.has(eventType)) {
      eventHandlers.set(eventType, [])
    }
    eventHandlers.get(eventType)!.push(handler)
  }

  /**
   * Remove a custom handler
   */
  function off(eventType: string, handler: (data: Record<string, unknown>) => void) {
    const handlers = eventHandlers.get(eventType)
    if (handlers) {
      const idx = handlers.indexOf(handler)
      if (idx >= 0) handlers.splice(idx, 1)
    }
  }

  async function startStream(
    url: string,
    body: Record<string, unknown>,
    token: string
  ): Promise<void> {
    if (abortController) {
      abortController.abort()
    }

    isStreaming.value = true
    content.value = ''
    error.value = null
    connectionState.value = 'connecting'

    abortController = new AbortController()

    try {
      await connect(url, body, token)
    } catch (err: unknown) {
      if (err instanceof DOMException && err.name === 'AbortError') {
        connectionState.value = 'disconnected'
        return
      }
      const message = err instanceof Error ? err.message : '连接失败'
      error.value = message
      connectionState.value = 'error'
      isStreaming.value = false
    }
  }

  async function connect(
    url: string,
    body: Record<string, unknown>,
    token: string
  ): Promise<void> {
    const response = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
        'Accept': 'text/event-stream',
      },
      body: JSON.stringify(body),
      signal: abortController!.signal,
    })

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`)
    }

    connectionState.value = 'connected'

    const reader = response.body!.getReader()
    const decoder = new TextDecoder()
    let buffer = ''
    let currentEvent = ''

    try {
      while (true) {
        const { done, value } = await reader.read()

        if (done) {
          connectionState.value = 'disconnected'
          break
        }

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() || ''

        for (const line of lines) {
          if (line === '') continue

          if (line.startsWith('event: ')) {
            currentEvent = line.slice(7).trim()
          } else if (line.startsWith('data: ')) {
            const dataStr = line.slice(6)
            try {
              const data = JSON.parse(dataStr)
              handleEvent(currentEvent, data)
            } catch {
              // Non-JSON data, skip
            }
          }
        }
      }
    } catch (err: unknown) {
      if (err instanceof DOMException && err.name === 'AbortError') {
        connectionState.value = 'disconnected'
        return
      }
      throw err
    } finally {
      reader.releaseLock()
    }

    // 兜底：流结束但无任何数据且无错误 → 视为异常
    if (!content.value && !error.value) {
      error.value = '服务未返回有效数据，请重试'
      connectionState.value = 'error'
    }

    isStreaming.value = false
  }

  function handleEvent(eventType: string, data: Record<string, unknown>): void {
    switch (eventType) {
      case 'token':
        content.value += (data.content as string) || ''
        break
      case 'error':
        error.value = data.message as string
        isStreaming.value = false
        break
      case 'done':
        isStreaming.value = false
        connectionState.value = 'disconnected'
        break
    }

    // Dispatch to custom handlers
    const handlers = eventHandlers.get(eventType)
    if (handlers) {
      handlers.forEach(h => h(data))
    }
  }

  function abort(): void {
    if (abortController) {
      abortController.abort()
      abortController = null
    }
    isStreaming.value = false
    connectionState.value = 'disconnected'
  }

  onUnmounted(() => {
    abort()
  })

  return {
    isStreaming,
    content,
    error,
    connectionState,
    startStream,
    abort,
    on,
    off,
  }
}
