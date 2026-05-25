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
          <el-button type="primary" :icon="Plus" @click="showAddCameraDialog">
            添加摄像头
          </el-button>
        </div>

        <div class="cameras-grid" v-if="cameras.length > 0">
          <div v-for="camera in cameras" :key="camera.id" class="camera-card">
            <VideoStream
              :source="camera.url"
              :location="camera.location"
              :camera-id="camera.id"
              :camera-name="camera.name"
              :auto-start="false"
              :source-type="camera.source_type"
              @started="handleStreamStarted(camera.id)"
              @stopped="handleStreamStopped(camera.id)"
              @anomaly="handleAnomaly"
              @error="handleStreamError"
              @config-updated="handleConfigUpdated(camera.id, $event)"
              @delete="handleDeleteCamera(camera)"
              :ref="el => setStreamRef(camera.id, el)"
            />
          </div>
        </div>

        <el-empty v-else description="暂无摄像头，请添加摄像头" :image-size="120">
          <el-button type="primary" :icon="Plus" @click="showAddCameraDialog">
            添加摄像头
          </el-button>
        </el-empty>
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

        <div class="status-tabs">
          <div
            class="status-tab"
            :class="{ active: activeStatusTab === 'pending' }"
            @click="activeStatusTab = 'pending'"
          >
            <span class="tab-label">待处理</span>
            <el-badge :value="pendingCount" :max="99" class="tab-badge" />
          </div>
          <div
            class="status-tab"
            :class="{ active: activeStatusTab === 'processed' }"
            @click="activeStatusTab = 'processed'"
          >
            <span class="tab-label">已处理</span>
            <el-badge :value="processedCount" :max="99" class="tab-badge" type="success" />
          </div>
        </div>

        <div class="alerts-list">
          <div v-for="alert in filteredAlerts" :key="alert.id" class="alert-item"
            :class="[`alert-${getAlertLevel(alert.anomaly_type)}`, { 'alert-processed': alert.status === 'processed' }]">
            <div class="alert-main">
              <div class="alert-header">
                <el-tag :type="getAnomalyTypeTagType(alert.anomaly_type)" size="default" effect="dark">
                  {{ alert.anomaly_type }}
                </el-tag>
                <el-tag 
                  :type="alert.status === 'pending' ? 'warning' : 'success'" 
                  size="small"
                  effect="plain"
                >
                  {{ alert.status === 'pending' ? '待处理' : '已处理' }}
                </el-tag>
              </div>
              <div class="alert-meta">
                <span class="alert-camera">
                  <el-icon><VideoCamera /></el-icon>
                  {{ getCameraDisplay(alert) }}
                </span>
                <span class="alert-time">
                  <el-icon><Clock /></el-icon>
                  {{ formatRelativeTime(alert.created_at) }}
                </span>
              </div>
            </div>
            <div class="alert-actions">
              <el-button
                v-if="alert.status === 'pending'"
                type="success"
                size="small"
                plain
                @click="handleMarkProcessed(alert)"
              >
                标记已处理
              </el-button>
              <el-button
                v-else
                type="warning"
                size="small"
                plain
                @click="handleMarkPending(alert)"
              >
                标记待处理
              </el-button>
              <el-button type="primary" size="small" :icon="View" @click="handleViewAlert(alert)">
                查看
              </el-button>
            </div>
          </div>

          <el-empty v-if="filteredAlerts.length === 0" :description="activeStatusTab === 'pending' ? '暂无待处理告警' : '暂无已处理告警'" :image-size="60" />
        </div>
      </div>
    </main>

    <AlertDialog v-model:visible="alertDialogVisible" :event="currentAlert" @confirm="handleAlertConfirm" />

    <el-dialog
      v-model="addCameraDialogVisible"
      title="添加摄像头"
      width="500px"
      :close-on-click-modal="false"
    >
      <el-form :model="newCameraForm" label-width="100px" :rules="cameraFormRules" ref="cameraFormRef">
        <el-form-item label="摄像头名称" prop="name">
          <el-input v-model="newCameraForm.name" placeholder="请输入摄像头名称，如：操场入口" />
        </el-form-item>
        <el-form-item label="摄像头位置" prop="location">
          <el-input v-model="newCameraForm.location" placeholder="请输入摄像头所在位置，如：教学楼一楼大厅" />
        </el-form-item>
        <el-form-item label="视频源类型" prop="source_type">
          <el-radio-group v-model="newCameraForm.source_type">
            <el-radio value="file">视频文件</el-radio>
            <el-radio value="rtsp">RTSP流</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item prop="url">
          <template #label>
            <span>{{ newCameraForm.source_type === 'rtsp' ? 'RTSP地址' : '视频路径' }}</span>
          </template>
          <el-input
            v-model="newCameraForm.url"
            :placeholder="newCameraForm.source_type === 'rtsp' ? 'rtsp://...' : 'videos/video01.mp4'"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="addCameraDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="isAddingCamera" @click="handleAddCamera">
          添加
        </el-button>
      </template>
    </el-dialog>
  </AppLayout>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Monitor, Warning, View, Plus, VideoCamera, Clock
} from '@element-plus/icons-vue'
import AppLayout from '@/components/common/AppLayout.vue'
import VideoStream from '@/components/monitor/VideoStream.vue'
import AlertDialog from '@/components/common/AlertDialog.vue'
import { getStreamStatus, getCameras, createCamera, deleteCamera } from '@/api/stream'
import { getLatestEvents, getTodayAlerts, updateEventStatus } from '@/api/event'
import { healthCheck } from '@/api/system'
import {
  formatRelativeTime,
  getAnomalyTypeTagType
} from '@/utils/format'
import {
  TIMER_CONFIG,
  getAnomalyTypeLevel
} from '@/constants'

const router = useRouter()

const cameras = ref([])
const streamRefs = ref({})

const activeStreamCount = ref(0)
const todayAlerts = ref(0)
const isSystemOnline = ref(true)
const recentAlerts = ref([])
const unreadAlerts = ref(0)

const activeStatusTab = ref('pending')
const pendingCount = ref(0)
const processedCount = ref(0)

const alertDialogVisible = ref(false)
const currentAlert = ref(null)

const addCameraDialogVisible = ref(false)
const isAddingCamera = ref(false)
const cameraFormRef = ref(null)
const newCameraForm = ref({
  name: '',
  location: '',
  url: '',
  source_type: 'file'
})

const cameraFormRules = {
  name: [{ required: true, message: '请输入摄像头名称', trigger: 'blur' }],
  url: [{ required: true, message: '请输入视频源地址', trigger: 'blur' }]
}

const getAlertLevel = getAnomalyTypeLevel

const getCameraDisplay = (alert) => {
  const name = alert.camera_name || '未知摄像头'
  const location = alert.camera_location || ''
  return location ? `${name} - ${location}` : name
}

const filteredAlerts = computed(() => {
  return recentAlerts.value.filter(alert => alert.status === activeStatusTab.value)
})

const setStreamRef = (cameraId, el) => {
  if (el) {
    streamRefs.value[cameraId] = el
  }
}

const showAddCameraDialog = () => {
  newCameraForm.value = {
    name: '',
    location: '',
    url: '',
    source_type: 'file'
  }
  addCameraDialogVisible.value = true
}

const handleAddCamera = async () => {
  try {
    await cameraFormRef.value.validate()
    isAddingCamera.value = true
    
    const response = await createCamera(newCameraForm.value)
    if (response?.data) {
      cameras.value.push(response.data)
      ElMessage.success('摄像头添加成功')
      addCameraDialogVisible.value = false
    }
  } catch (error) {
    if (error !== false) {
      ElMessage.error('添加摄像头失败')
    }
  } finally {
    isAddingCamera.value = false
  }
}

const handleDeleteCamera = async (camera) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除摄像头"${camera.name}"吗？`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await deleteCamera(camera.id)
    cameras.value = cameras.value.filter(c => c.id !== camera.id)
    delete streamRefs.value[camera.id]
    ElMessage.success('摄像头已删除')
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除摄像头失败')
    }
  }
}

const handleMarkProcessed = async (alert) => {
  try {
    await updateEventStatus(alert.id, 'processed')
    alert.status = 'processed'
    pendingCount.value = Math.max(0, pendingCount.value - 1)
    processedCount.value++
    ElMessage.success('已标记为已处理')
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

const handleMarkPending = async (alert) => {
  try {
    await updateEventStatus(alert.id, 'pending')
    alert.status = 'pending'
    processedCount.value = Math.max(0, processedCount.value - 1)
    pendingCount.value++
    ElMessage.success('已标记为待处理')
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

const handleStreamStarted = (cameraId) => {
  updateActiveStreamCount()
}

const handleStreamStopped = (cameraId) => {
  updateActiveStreamCount()
}

const updateActiveStreamCount = () => {
  let count = 0
  Object.values(streamRefs.value).forEach(ref => {
    if (ref?.isRunning) {
      count++
    }
  })
  activeStreamCount.value = count
}

const handleStreamError = ({ error }) => {
  ElMessage.error(`视频流错误: ${error}`)
}

const handleAnomaly = (event) => {
  currentAlert.value = event
  alertDialogVisible.value = true
  unreadAlerts.value++
}

const handleViewAlert = (alert) => {
  currentAlert.value = alert
  alertDialogVisible.value = true
}

const handleAlertConfirm = async () => {
  try {
    if (currentAlert.value && currentAlert.value.status === 'pending') {
      await updateEventStatus(currentAlert.value.id, 'processed')
      currentAlert.value.status = 'processed'
      pendingCount.value = Math.max(0, pendingCount.value - 1)
      processedCount.value++
    }
    unreadAlerts.value = Math.max(0, unreadAlerts.value - 1)
  } catch (error) {
    ElMessage.error('确认处理失败')
  }
}

const handleConfigUpdated = (cameraId, config) => {
  const camera = cameras.value.find(c => c.id === cameraId)
  if (camera) {
    camera.name = config.cameraName
    camera.url = config.source
    camera.location = config.location
    camera.source_type = config.sourceType
  }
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
    const response = await getLatestEvents(20)
    const events = response?.data || []
    recentAlerts.value = events
    pendingCount.value = events.filter(e => e.status === 'pending').length
    processedCount.value = events.filter(e => e.status === 'processed').length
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

const loadCameras = async () => {
  try {
    const response = await getCameras()
    cameras.value = response?.data || []
  } catch (error) {
    console.warn('获取摄像头列表失败:', error)
    cameras.value = []
  }
}

let healthTimer = null
let alertsTimer = null

onMounted(() => {
  checkSystemHealth()
  loadCameras()
  refreshAlerts()
  refreshTodayAlerts()

  healthTimer = setInterval(checkSystemHealth, TIMER_CONFIG.healthCheck)

  alertsTimer = setInterval(() => {
    refreshAlerts()
    refreshTodayAlerts()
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
  grid-template-columns: 1fr minmax(320px, 400px);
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

.cameras-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 20px;
}

@media (max-width: 1200px) {
  .cameras-grid {
    grid-template-columns: 1fr;
  }
}

.camera-card {
  min-height: 300px;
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

.status-tabs {
  display: flex;
  gap: 8px;
  margin-bottom: 16px;
}

.status-tab {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  border-radius: 6px;
  cursor: pointer;
  background: #f5f7fa;
  transition: all 0.3s;
  font-size: 14px;

  &:hover {
    background: #e6e8eb;
  }

  &.active {
    background: var(--primary-color);
    color: #fff;

    .tab-badge :deep(.el-badge__content) {
      background: #fff;
      color: var(--primary-color);
    }
  }

  .tab-label {
    font-weight: 500;
  }

  .tab-badge {
    :deep(.el-badge__content) {
      height: 16px;
      line-height: 16px;
      padding: 0 5px;
      font-size: 11px;
    }
  }
}

.alerts-list {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding-right: 4px;
}

.alert-item {
  display: flex;
  flex-direction: column;
  padding: 14px 16px;
  border-radius: 8px;
  border-left: 4px solid var(--border-light);
  background: #f9fafc;
  transition: all 0.3s;
  gap: 12px;
  word-break: break-word;
  overflow-wrap: break-word;

  &:hover {
    background: #f5f7fa;
    transform: translateX(2px);
  }

  &.alert-critical {
    border-left-color: var(--danger-color);
    background: linear-gradient(90deg, #fef2f2 0%, #fff 100%);
  }

  &.alert-high {
    border-left-color: var(--warning-color);
    background: linear-gradient(90deg, #fff7e6 0%, #fff 100%);
  }

  &.alert-processed {
    background: linear-gradient(90deg, #f0f9f0 0%, #fff 100%);
    border-left-color: #67c23a;
  }
}

.alert-main {
  flex: 1;
}

.alert-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
}

.alert-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
  font-size: 13px;
  color: var(--text-secondary);
}

.alert-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  padding-top: 8px;
  border-top: 1px dashed var(--border-light);
}

.alert-camera {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  color: var(--text-regular);
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.alert-time {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: var(--text-secondary);
}

@media (max-width: 1400px) {
  .monitor-main {
    grid-template-columns: 1fr minmax(280px, 360px);
  }

  .alerts-section {
    max-height: 400px;
  }
}

@media (max-width: 1200px) {
  .monitor-main {
    grid-template-columns: 1fr;
    grid-template-rows: auto 1fr;
  }

  .alerts-section {
    max-height: 350px;
    min-width: 0;
  }

  .cameras-grid {
    grid-template-columns: 1fr;
  }
}
</style>
