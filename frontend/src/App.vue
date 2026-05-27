<template>
  <!-- 根组件 -->
  <div id="app" class="app-container">
    <!-- router-view根据当前URL动态替换为对应的页面 -->
    <!-- 路由说明：
         localhost:3000/ → 重定向到 /monitor
         localhost:3000/monitor → Monitor.vue （监控大屏）
         localhost:3000/history → History.vue （历史查询）
    -->
    <router-view />
  </div>
</template>

<script setup>
</script>

<style lang="scss">
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

html,
body,
#app {
  width: 100%;
  height: 100%;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
  font-size: 14px;
  color: #333;
  background-color: #f5f7fa;
}

.app-container {
  width: 100%;
  height: 100%;
  overflow: hidden;
}

// 滚动条样式
::-webkit-scrollbar {
  width: 8px;
  height: 8px;
}

::-webkit-scrollbar-track {
  background: #f1f1f1;
  border-radius: 4px;
}

::-webkit-scrollbar-thumb {
  background: #c1c1c1;
  border-radius: 4px;
}

::-webkit-scrollbar-thumb:hover {
  background: #a8a8a8;
}
</style>
