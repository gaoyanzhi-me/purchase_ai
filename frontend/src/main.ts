import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import zhCn from 'element-plus/dist/locale/zh-cn.mjs'
import { ElMessage } from 'element-plus'
import 'element-plus/dist/index.css'
import App from './App.vue'
import router from './router'

// 全局样式（按顺序）
import './styles/reset.scss'
import './styles/global.scss'
import './styles/element-overrides.scss'

const app = createApp(App)

const pinia = createPinia()
app.use(pinia)

app.use(router)
app.use(ElementPlus, { locale: zhCn as any })

app.config.errorHandler = (err, instance, info) => {
  console.error('[Global Error]', err, info)
  const message = err instanceof Error ? err.message : '未知错误'
  ElMessage.error(`应用错误: ${message}`)
}

app.mount('#app')
