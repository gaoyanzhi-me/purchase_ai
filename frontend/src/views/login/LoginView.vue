<template>
  <div class="login-container">
    <div class="login-card">
      <div class="login-logo">
        <div class="logo-icon">
          <svg viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
            <rect x="4" y="12" width="8" height="14" rx="1.5" fill="currentColor" opacity="0.7"/>
            <rect x="12" y="6" width="8" height="20" rx="1.5" fill="currentColor" opacity="0.85"/>
            <rect x="20" y="9" width="8" height="17" rx="1.5" fill="currentColor"/>
            <path d="M4 26L12 14L20 20L28 9" stroke="#fff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" opacity="0.5"/>
          </svg>
        </div>
      </div>
      <h1 class="login-title">采购智能 AI Agent 平台</h1>
      <p class="login-subtitle">智能化采购管理，驱动企业决策</p>
      <el-form
        ref="formRef"
        :model="loginForm"
        :rules="rules"
        label-position="top"
        @keyup.enter="handleLogin"
      >
        <el-form-item prop="username">
          <el-input
            v-model="loginForm.username"
            placeholder="请输入用户名"
            :prefix-icon="User"
            size="large"
          />
        </el-form-item>
        <el-form-item prop="password">
          <el-input
            v-model="loginForm.password"
            type="password"
            placeholder="请输入密码"
            :prefix-icon="Lock"
            size="large"
            show-password
          />
        </el-form-item>
        <el-form-item>
          <el-button
            type="primary"
            size="large"
            :loading="loading"
            @click="handleLogin"
            class="login-button"
          >
            {{ loading ? '登录中...' : '登 录' }}
          </el-button>
        </el-form-item>
      </el-form>
      <div v-if="errorMessage" class="login-error">
        <el-alert :title="errorMessage" type="error" show-icon :closable="false" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { User, Lock } from '@element-plus/icons-vue'
import type { FormInstance, FormRules } from 'element-plus'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const authStore = useAuthStore()

const formRef = ref<FormInstance>()
const loading = ref(false)
const errorMessage = ref('')

const loginForm = reactive({
  username: '',
  password: '',
})

const rules: FormRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 2, max: 50, message: '用户名长度 2-50 字符', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 128, message: '密码长度 6-128 字符', trigger: 'blur' },
  ],
}

async function handleLogin() {
  errorMessage.value = ''

  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  loading.value = true
  try {
    await authStore.login(loginForm)
    ElMessage.success('登录成功')
    router.push('/chat')
  } catch (error: any) {
    errorMessage.value = error.message || '登录失败，请重试'
    ElMessage.error(error.message || '登录失败，请重试')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped lang="scss">
.login-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  padding: 24px;
  background: linear-gradient(135deg, #0F3B3E 0%, #0A2A2C 55%, #103B3F 100%);
}

.login-card {
  width: 100%;
  max-width: 400px;
  padding: 44px 40px 40px;
  background: rgba(255, 255, 255, 0.96);
  border: 1px solid rgba(255, 255, 255, 0.6);
  border-radius: 20px;
  box-shadow: 0 20px 60px rgba(15, 59, 62, 0.28), 0 8px 24px rgba(0, 0, 0, 0.06);
  backdrop-filter: blur(10px);
}

.login-logo {
  display: flex;
  justify-content: center;
  margin-bottom: 24px;

  .logo-icon {
    width: 56px;
    height: 56px;
    border-radius: 16px;
    background: linear-gradient(135deg, #F97316 0%, #FB923C 100%);
    color: #fff;
    font-size: 24px;
    font-weight: 700;
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 8px 20px rgba(249, 115, 22, 0.35);
  }
}

.login-title {
  text-align: center;
  font-size: 24px;
  font-weight: 700;
  color: #0F3B3E;
  margin: 0 0 8px;
  letter-spacing: 0.5px;
}

.login-subtitle {
  text-align: center;
  font-size: 14px;
  color: #6B7280;
  margin: 0 0 32px;
}

:deep(.el-form) {
  .el-form-item {
    margin-bottom: 20px;
  }

  .el-form-item__label {
    color: #0F3B3E;
    font-weight: 500;
    padding-bottom: 4px;
  }
}

:deep(.el-input__wrapper) {
  background-color: #F8FAFB;
  border-radius: 10px;
  box-shadow: 0 0 0 1px #D1D5DB inset;
  padding: 0 14px;

  &.is-focus {
    box-shadow: 0 0 0 1px #0F3B3E inset, 0 0 0 4px rgba(15, 59, 62, 0.08);
  }
}

:deep(.el-input__inner) {
  color: #1F2937;
  height: 46px;

  &::placeholder {
    color: #9CA3AF;
  }
}

:deep(.el-input__icon) {
  color: #9CA3AF;
}

.login-button {
  width: 100%;
  margin-top: 8px;
  height: 46px;
  border-radius: 10px;
  font-size: 16px;
  font-weight: 600;
  letter-spacing: 2px;
  border: none;
  background: linear-gradient(135deg, #F97316 0%, #FB923C 100%);
  box-shadow: 0 8px 20px rgba(249, 115, 22, 0.32);
  transition: transform 0.2s, box-shadow 0.2s;

  &:hover {
    transform: translateY(-1px);
    box-shadow: 0 12px 24px rgba(249, 115, 22, 0.4);
  }

  &:active {
    transform: translateY(0);
  }
}

.login-error {
  margin-top: 16px;
}
</style>
