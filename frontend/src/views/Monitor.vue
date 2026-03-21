<template>
  <AppLayout :show-status="true" :active-stream-count="activeStreamCount" :today-alerts="todayAlerts"
    :is-system-online="isSystemOnline">
    <main class="monitor-main">
      <div class="stream-section">
        <div class="section-header">
          <h2 class="section-title">
            <el-icon>
              <Monitor />
            </el-icon>
            实时监控
          </h2>
        </div>

        <div class="single-stream-container">
          <VideoStream
            :source="cameraSource"
            :location="cameraLocation"
            :camera-id="cameraId"
            :auto-start="false"
            :source-type="cameraSourceType"
            @started="handleStreamStarted"
            @stopped="handleStreamStopped"
            @anomaly="handleAnomaly"
            @error="handleStreamError"
            @config-updated="handleConfigUpdated"
            ref="streamRef"
          />
        </div>
      </div>

      <div class="alerts-section">
        <div class="section-header">
          <h2 class="section-title">
            <el-icon class="alert-title-icon">
              <Warning />
            </el-icon>
            最新告警
          </h2>
          <el-badge :value="unreadAlerts" :hidden="unreadAlerts === 0" class="badge-item">
            <el-button link type="primary" @click="goToHistory">查看全部</el-button>
          </el-badge>
        </div>

        <div class="alerts-list">
          <div v-for="alert in recentAlerts" :key="alert.id" class="alert-item"
            :class="`alert-${getAlertLevel(alert.anomaly_type)}`">
            <div class="alert-info">
              <el-tag :type="getAnomalyTypeTagType(alert.anomaly_type)" size="small">
                {{ alert.anomaly_type }}
              </el-tag>
              <span class="alert-camera">{{ alert.camera_location }}</span>
              <span class="alert-time">{{ formatRelativeTime(alert.created_at) }}</span>
            </div>
            <el-button link type="primary" :icon="View" @click="handleViewAlert(alert)">
              查看
            </el-button>
          </div>

          <el-empty v-if="recentAlerts.length === 0" description="暂无告警" :image-size="60" />
        </div>
      </div>
    </main>

    <AlertDialog v-model:visible="alertDialogVisible" :event="currentAlert" @confirm="handleAlertConfirm" />
  </AppLayout>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  Monitor, Warning, View
} from '@element-plus/icons-vue'
import AppLayout from '@/components/common/AppLayout.vue'
import VideoStream from '@/components/monitor/VideoStream.vue'
import AlertDialog from '@/components/common/AlertDialog.vue'
import { getStreamStatus, listVideoFiles, getCamera } from '@/api/stream'
import { getLatestEvents, getTodayAlerts } from '@/api/event'
import { healthCheck } from '@/api/system'
import {
  formatRelativeTime,
  getAnomalyTypeTagType
} from '@/utils/format'
import {
  CAMERA_CONFIG,
  ANOMALY_TYPE_OPTIONS,
  TIMER_CONFIG,
  getAnomalyTypeLevel
} from '@/constants'

const router = useRouter()

const cameraSource = ref(CAMERA_CONFIG.DEFAULT_CAMERA.source)
const cameraLocation = ref(CAMERA_CONFIG.DEFAULT_CAMERA.location)
const cameraSourceType = ref(CAMERA_CONFIG.DEFAULT_CAMERA.sourceType || 'file')
const cameraId = ref(1)
const streamRef = ref(null)

const activeStreamCount = ref(0)
const todayAlerts = ref(0)
const isSystemOnline = ref(true)
const recentAlerts = ref([])
const unreadAlerts = ref(0)

const alertDialogVisible = ref(false)
const currentAlert = ref(null)

const getAlertLevel = getAnomalyTypeLevel

const handleStreamStarted = () => {
  activeStreamCount.value = 1
}

const handleStreamStopped = () => {
  activeStreamCount.value = 0
}

const handleStreamError = ({ error }) => {
  ElMessage.error(`视频流错误: ${error}`)
}

const handleAnomaly = (event) => {
  currentAlert.value = event
  alertDialogVisible.value = true
  unreadAlerts.value++
  if (streamRef.value) {
    streamRef.value.setLastAnomaly(event)
  }
}

const handleViewAlert = (alert) => {
  currentAlert.value = alert
  alertDialogVisible.value = true
}

const handleAlertConfirm = () => {
  unreadAlerts.value = Math.max(0, unreadAlerts.value - 1)
}

const handleConfigUpdated = (config) => {
  cameraSource.value = config.source
  cameraLocation.value = config.location
  cameraSourceType.value = config.sourceType
}

const goToHistory = () => {
  router.push('/history')
}

const checkSystemHealth = async () => {
  try {
    await healthCheck()
    isSystemOnline.value = true
  } catch (error) {
    isSystemOnline.value = false
  }
}

const refreshAlerts = async () => {
  try {
    const response = await getLatestEvents(10)
    recentAlerts.value = response?.data || []
  } catch (error) {
    console.warn('获取最新告警失败:', error)
    recentAlerts.value = []
  }
}

const refreshTodayAlerts = async () => {
  try {
    const response = await getTodayAlerts()
    todayAlerts.value = response?.data?.length || 0
  } catch (error) {
    console.warn('获取今日告警统计失败:', error)
    todayAlerts.value = 0
  }
}

const refreshStreamStatus = async () => {
  try {
    const response = await getStreamStatus()
    if (response?.data) {
      activeStreamCount.value = response.data.is_running ? 1 : 0
    }
  } catch (error) {
    console.warn('获取流状态失败:', error)
  }
}

const loadCameraConfig = async () => {
  try {
    const response = await getCamera()
    if (response?.data) {
      cameraSource.value = response.data.url
      cameraLocation.value = response.data.location
      cameraSourceType.value = response.data.source_type || 'file'
      cameraId.value = response.data.camera_id || 1
    }
  } catch (error) {
    console.warn('获取摄像头配置失败:', error)
  }
}

let healthTimer = null
let alertsTimer = null

onMounted(() => {
  checkSystemHealth()
  refreshAlerts()
  refreshTodayAlerts()
  refreshStreamStatus()
  loadCameraConfig()

  healthTimer = setInterval(checkSystemHealth, TIMER_CONFIG.healthCheck)

  alertsTimer = setInterval(() => {
    refreshAlerts()
    refreshTodayAlerts()
    refreshStreamStatus()
  }, TIMER_CONFIG.refreshAlerts)
})

onUnmounted(() => {
  if (healthTimer) clearInterval(healthTimer)
  if (alertsTimer) clearInterval(alertsTimer)
})
</script>

<style lang="scss" scoped>
.monitor-main {
  flex: 1;
  padding: 24px;
  display: grid;
  grid-template-columns: 1fr 320px;
  gap: 24px;
  overflow: auto;
}

.stream-section {
  display: flex;
  flex-direction: column;
  background: #fff;
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  overflow: auto;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 18px;
  font-weight: 600;
  color: var(--text-primary);
}

.alert-title-icon {
  color: var(--danger-color);
}

.badge-item {
  :deep(.el-badge__content) {
    background: var(--danger-color);
  }
}

.single-stream-container {
  flex: 0 0 auto;
  width: 100%;
}

.alerts-section {
  display: flex;
  flex-direction: column;
  background: #fff;
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  overflow: hidden;
}

.alerts-list {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.alert-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px;
  border-radius: 6px;
  border-left: 4px solid var(--border-light);
  background: #f9fafc;
  transition: all 0.3s;

  &:hover {
    background: #f5f7fa;
  }

  &.alert-critical {
    border-left-color: var(--danger-color);
    background: #fef2f2;
  }

  &.alert-high {
    border-left-color: var(--warning-color);
    background: #fff7e6;
  }
}

.alert-info {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1;
  flex-wrap: wrap;
}

.alert-camera {
  font-size: 13px;
  color: var(--text-regular);
}

.alert-time {
  font-size: 12px;
  color: var(--text-secondary);
}

@media (max-width: 1400px) {
  .monitor-main {
    grid-template-columns: 1fr;
    grid-template-rows: auto 1fr;
  }

  .alerts-section {
    max-height: 300px;
  }
}
</style>
