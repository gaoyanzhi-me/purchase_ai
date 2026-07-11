<template>
  <div class="chat-input-container">
    <div class="chat-input-bar">
      <el-input
        v-model="text"
        type="textarea"
        :rows="1"
        :autosize="{ minRows: 1, maxRows: 6 }"
        placeholder="输入您的采购需求，按 Enter 发送..."
        :disabled="disabled"
        class="message-textarea"
        @keydown.enter.exact.prevent="handleSend"
        @keydown.shift.enter.prevent="handleNewline"
      />

      <el-button
        type="primary"
        :disabled="!canSend || disabled"
        :loading="isSending"
        :icon="Promotion"
        class="send-button"
        @click="handleSend"
      >
        发送
      </el-button>
    </div>
    <div class="input-hint">
      <span>Enter 发送，Shift+Enter 换行</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { Promotion } from '@element-plus/icons-vue'

const props = withDefaults(defineProps<{
  disabled?: boolean
  isSending?: boolean
}>(), {
  disabled: false,
  isSending: false,
})

const emit = defineEmits<{
  send: [message: string, fileIds: string[]]
}>()

const text = ref('')

const canSend = computed(() => text.value.trim().length > 0)

function handleSend() {
  if (!canSend.value || props.disabled) return
  const msg = text.value.trim()
  text.value = ''
  emit('send', msg, [])
}

function handleNewline() {
  text.value += '\n'
}
</script>

<style scoped lang="scss">
.chat-input-container {
  background: #fff;
  border-top: 1px solid #e5e7eb;
  padding: 12px 20px;
}

.chat-input-bar {
  display: flex;
  align-items: flex-end;
  gap: 10px;
}

.message-textarea {
  flex: 1;

  :deep(.el-textarea__inner) {
    background: #f9fafb;
    border-color: #e5e7eb;
    border-radius: 10px;
    resize: none;
    font-size: 14px;
    line-height: 1.5;
    min-height: 40px;
    padding: 10px 14px;
    transition: border-color 0.2s;

    &:focus {
      border-color: #0F3B3E;
      background: #fff;
      box-shadow: 0 0 0 3px rgba(15, 59, 62, 0.08);
    }
  }
}

.send-button {
  height: 40px;
  border-radius: 10px;
  padding: 0 20px;
  font-weight: 500;
  flex-shrink: 0;
}

.input-hint {
  display: flex;
  justify-content: flex-end;
  padding: 6px 4px 0;
  font-size: 11px;
  color: #9ca3af;
}
</style>
