import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import router from './router'
import App from './App.vue'
import './styles/index.scss'

const app = createApp(App)

// 注册所有Element Plus图标
for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component)
}

// 注册Pinia状态管理，根据router切换状态
// 匹配路由，根据路由切换状态
app.use(createPinia())
app.use(router)
app.use(ElementPlus)

// 挂载应用到 #app 元素
// 当浏览器加载到这个位置时，会自动渲染App.vue组件
app.mount('#app')
