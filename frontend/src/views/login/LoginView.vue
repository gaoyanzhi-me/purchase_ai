<template>
  <div class="login-container">
    <div class="login-card">
      <div class="login-logo">
        <div class="logo-icon">采</div>
      </div>
      <h1 class="login-title">采购智能 AI Agent 平台</h1>
      <p class="login-subtitle">智能化采购管理，驱动企业决策</p>
      <el-form
        ref="formRef"
        :model="loginForm"
        :rules="rules"
        @keyup.enter="handleLogin"
      >
        <el-form-item prop="username" label="用户名">
          <el-input
            v-model="loginForm.username"
            placeholder="请输入用户名"
            :prefix-icon="User"
            size="large"
          />
        </el-form-item>
        <el-form-item prop="password" label="密码">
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
    router.push('/chat')
  } catch (error: any) {
    errorMessage.value = error.message || '登录失败，请重试'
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
  background: linear-gradient(135deg, #014db2 0%, #001645 100%);
}

.login-card {
  width: 420px;
  padding: 48px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 16px 48px rgba(0, 0, 0, 0.2);
}

.login-logo {
  display: flex;
  justify-content: center;
  margin-bottom: 20px;

  .logo-icon {
    width: 48px;
    height: 48px;
    border-radius: 10px;
    background: #014db2;
    color: #fff;
    font-size: 22px;
    font-weight: 700;
    display: flex;
    align-items: center;
    justify-content: center;
  }
}

.login-title {
  text-align: center;
  font-size: 22px;
  font-weight: 700;
  color: #0a1628;
  margin: 0 0 8px;
}

.login-subtitle {
  text-align: center;
  font-size: 14px;
  color: #6b7280;
  margin: 0 0 28px;
}

:deep(.el-form-item__label) {
  color: #0a1628;
  font-weight: 500;
}

:deep(.el-input__wrapper) {
  background-color: #f9f9f9;
  box-shadow: 0 0 0 1px #e5e7eb inset;

  &.is-focus {
    box-shadow: 0 0 0 1px #014db2 inset;
  }
}

.login-button {
  width: 100%;
  margin-top: 8px;
  border-radius: 8px;
}

.login-error {
  margin-top: 16px;
}
</style>
