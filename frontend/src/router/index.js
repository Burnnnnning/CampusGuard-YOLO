import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    // 实现跟路径重定向到 /monitor 页面
    path: '/',
    redirect: '/monitor'
  },
  {
    path: '/monitor',
    name: 'Monitor',
    component: () => import('@/views/Monitor.vue'),
    meta: {
      title: '监控大屏',
      icon: 'Monitor'
    }
  },
  {
    path: '/history',
    name: 'History',
    component: () => import('@/views/History.vue'),
    meta: {
      title: '历史查询',
      icon: 'Document'
    }
  }
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes
})

// 路由守卫
router.beforeEach((to, from, next) => {
  // 设置页面标题
  document.title = `${to.meta.title || 'YOLO监控系统'} - ${import.meta.env.VITE_APP_TITLE}`
  next()
})

// 导出路由实例，用于在其他文件中调用
// 在其他文件中直接用import router from '@/router/index.js'即可使用
export default router
