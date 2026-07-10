<template>
  <div class="chat-input-container">
    <div v-if="attachments.length > 0" class="attachment-preview">
      <div v-for="(file, idx) in attachments" :key="idx" class="attachment-tag">
        <el-icon><Document /></el-icon>
        <span class="file-name">{{ file }}</span>
        <el-icon class="remove-btn" @click="removeAttachment(idx)"><Close /></el-icon>
      </div>
    </div>
    <div class="chat-input-bar">
      <el-upload
        ref="uploadRef"
        class="upload-trigger"
        :show-file-list="false"
        :before-upload="handleBeforeUpload"
        :http-request="handleUpload"
        :disabled="disabled"
        accept=".jpg,.jpeg,.png,.pdf"
      >
        <el-button
          text
          :disabled="disabled"
          class="attach-button"
          :title="uploading ? '上传中...' : '上传附件'"
        >
          <el-icon :class="{ spinning: uploading }">
            <Loading v-if="uploading" />
            <Paperclip v-else />
          </el-icon>
        </el-button>
      </el-upload>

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
      <span>支持 jpg / png / pdf 文件上传</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { Paperclip, Promotion, Loading, Document, Close } from '@element-plus/icons-vue'
import type { UploadInstance, UploadRequestOptions } from 'element-plus'
import { uploadFileApi } from '@/api/upload'
import { useAuthStore } from '@/stores/auth'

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

const authStore = useAuthStore()
const uploadRef = ref<UploadInstance>()

const text = ref('')
const attachments = ref<string[]>([])
const fileIds = ref<string[]>([])
const uploading = ref(false)

const canSend = computed(() => text.value.trim().length > 0 || fileIds.value.length > 0)

function handleSend() {
  if (!canSend.value || props.disabled) return
  const msg = text.value.trim()
  const files = [...fileIds.value]
  text.value = ''
  attachments.value = []
  fileIds.value = []
  emit('send', msg || '请帮我分析上传的文件', files)
}

function handleNewline() {
  text.value += '\n'
}

function removeAttachment(idx: number) {
  attachments.value.splice(idx, 1)
  fileIds.value.splice(idx, 1)
}

async function handleBeforeUpload(file: File): Promise<boolean> {
  const ext = file.name.split('.').pop()?.toLowerCase()
  const allowed = ['jpg', 'jpeg', 'png', 'pdf']
  if (!ext || !allowed.includes(ext)) {
    return false
  }
  const maxSize = 10 * 1024 * 1024 // 10MB
  if (file.size > maxSize) {
    return false
  }
  return true
}

async function handleUpload(options: UploadRequestOptions) {
  uploading.value = true
  try {
    const result = await uploadFileApi(options.file as File)
    if (result.file_id) {
      fileIds.value.push(result.file_id)
      attachments.value.push(options.file.name || result.file_name)
    }
  } catch (err) {
    console.error('上传失败:', err)
  } finally {
    uploading.value = false
  }
}
</script>

<style scoped lang="scss">
.chat-input-container {
  background: #fff;
  border-top: 1px solid #e5e7eb;
  padding: 12px 20px;
}

.attachment-preview {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 10px;
}

.attachment-tag {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  border-radius: 6px;
  font-size: 12px;
  color: #014db2;

  .file-name {
    max-width: 150px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .remove-btn {
    cursor: pointer;
    color: #9ca3af;
    font-size: 14px;
    &:hover { color: #ef4444; }
  }
}

.chat-input-bar {
  display: flex;
  align-items: flex-end;
  gap: 10px;
}

.attach-button {
  height: 40px;
  width: 40px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  color: #6b7280;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;

  &:hover:not(:disabled) {
    border-color: #014db2;
    color: #014db2;
    background: #eff6ff;
  }
}

.spinning {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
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
      border-color: #014db2;
      background: #fff;
      box-shadow: 0 0 0 3px rgba(1, 77, 178, 0.08);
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
  justify-content: space-between;
  padding: 6px 4px 0;
  font-size: 11px;
  color: #9ca3af;
}
</style>
