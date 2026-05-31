<template>
  <!-- 上半部分写死，下半部分根据slot内容 -->
  <div class="app-layout">
    <AppHeader
      :show-status="showStatus"
      :active-stream-count="activeStreamCount"
      :today-alerts="todayAlerts"
      :is-system-online="isSystemOnline"
    />
    <slot />
  </div>
</template>

<script setup>
import AppHeader from './AppHeader.vue'

defineProps({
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
</script>

<style lang="scss" scoped>
.app-layout {
  display: flex;
  flex-direction: column;
  width: 100%;
  height: 100%;
  background: var(--bg-page);
}

// 确保导航链接可点击
:deep(.nav-menu) {
  .nav-item {
    pointer-events: auto !important;
  }
}
</style>
