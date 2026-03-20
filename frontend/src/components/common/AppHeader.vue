<template>
  <header class="app-header">
    <div class="header-left">
      <el-icon class="logo-icon" :size="28" color="var(--primary-color)">
        <component :is="headerIcon" />
      </el-icon>
      <h1 class="app-title">{{ appTitle }}</h1>
    </div>
    <div class="header-right">
      <!-- 状态指示器 -->
      <div v-if="showStatus" class="status-indicators">
        <div class="status-item">
          <el-icon class="status-icon active-stream-icon"><VideoPlay /></el-icon>
          <span class="status-label">活跃流</span>
          <span class="status-value">{{ activeStreamCount }}</span>
        </div>
        <div class="status-item">
          <el-icon class="status-icon alert-icon"><Warning /></el-icon>
          <span class="status-label">今日告警</span>
          <span class="status-value">{{ todayAlerts }}</span>
        </div>
        <div class="status-item">
          <el-icon class="status-icon" :class="{ online: isSystemOnline, offline: !isSystemOnline }">
            <component :is="isSystemOnline ? Connection : CircleClose" />
          </el-icon>
          <span class="status-label">系统状态</span>
          <span class="status-value" :class="{ online: isSystemOnline, offline: !isSystemOnline }">
            {{ isSystemOnline ? '在线' : '离线' }}
          </span>
        </div>
      </div>
      <!-- 导航菜单 -->
      <nav class="nav-menu">
        <router-link to="/monitor" class="nav-item" :class="{ active: isActive('/monitor') }">
          <el-icon><Monitor /></el-icon>
          监控大屏
        </router-link>
        <router-link to="/history" class="nav-item" :class="{ active: isActive('/history') }">
          <el-icon><Document /></el-icon>
          历史查询
        </router-link>
      </nav>
    </div>
  </header>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import {
  Monitor, Document, VideoPlay, Warning, Connection, CircleClose
} from '@element-plus/icons-vue'

const props = defineProps({
  showStatus: {
    type: Boolean,
    default: true
  },
  activeStreamCount: {
    type: Number,
    default: 0
  },
  todayAlerts: {
    type: Number,
    default: 0
  },
  isSystemOnline: {
    type: Boolean,
    default: true
  }
})

const route = useRoute()
const appTitle = import.meta.env.VITE_APP_TITLE || 'YOLO监控系统'

// 根据当前路由判断显示的图标
const headerIcon = computed(() => {
  return route.path.startsWith('/monitor') ? Monitor : Document
})

// 判断当前路由是否激活
const isActive = (path) => {
  return route.path.startsWith(path)
}
</script>

<style lang="scss" scoped>
.app-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 24px;
  height: 64px;
  background: #fff;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  position: relative;
  z-index: 100;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.logo-icon {
  color: var(--primary-color);
}

.app-title {
  font-size: 20px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 24px;
}

.status-indicators {
  display: flex;
  gap: 24px;
}

.status-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 14px;
}

.status-icon {
  font-size: 18px;
  color: var(--text-secondary);

  &.active-stream-icon {
    color: var(--success-color);
  }

  &.alert-icon {
    color: var(--danger-color);
  }

  &.online {
    color: var(--success-color);
  }

  &.offline {
    color: var(--danger-color);
  }
}

.status-label {
  color: var(--text-secondary);
}

.status-value {
  font-weight: 600;
  color: var(--text-primary);

  &.online {
    color: var(--success-color);
  }

  &.offline {
    color: var(--danger-color);
  }
}

.nav-menu {
  display: flex;
  gap: 8px;
}

.nav-item {
  padding: 8px 16px;
  border-radius: 4px;
  color: var(--text-regular);
  text-decoration: none;
  transition: all 0.3s;
  display: flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  position: relative;
  z-index: 10;

  &:hover {
    background: #f5f7fa;
    color: var(--primary-color);
  }

  &.active {
    background: var(--primary-color);
    color: #fff;
  }
}

// 响应式
@media (max-width: 768px) {
  .app-header {
    padding: 0 16px;
  }

  .status-indicators {
    display: none;
  }

  .nav-menu {
    .nav-item {
      padding: 6px 12px;
      font-size: 14px;
    }
  }

  .app-title {
    font-size: 18px;
  }
}
</style>
