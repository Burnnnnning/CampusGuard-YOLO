<template>
  <AppLayout :show-status="true" :active-stream-count="activeStreamCount" :today-alerts="todayAlerts"
    :is-system-online="isSystemOnline">
    <main class="monitor-main">
      <!-- 视频流网格 -->
      <div class="stream-section">
        <div class="section-header">
          <h2 class="section-title">
            <el-icon>
              <Monitor />
            </el-icon>
            实时监控
          </h2>
          <el-button type="primary" :icon="Plus" @click="handleAddCamera">
            添加摄像头
          </el-button>
        </div>

        <div class="stream-grid" :class="`grid-${streamCount}`">
          <VideoStream v-for="stream in streams" :key="stream.cameraId" :camera-id="stream.cameraId"
            :source="stream.source" :location="stream.location" :auto-start="stream.autoStart"
            :is-video-file="stream.isVideoFile" :video-file="stream.videoFile"
            @started="handleStreamStarted" @stopped="handleStreamStopped" @anomaly="handleAnomaly"
            @error="handleStreamError" ref="streamRefs" />

          <!-- 添加摄像头占位卡片 -->
          <div v-if="streams.length < maxStreams" class="add-camera-card" @click="handleAddCamera">
            <el-icon class="add-icon" :size="48">
              <Plus />
            </el-icon>
            <p>添加摄像头</p>
          </div>
        </div>
      </div>

      <!-- 最新告警列表 -->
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
              <span class="alert-camera">摄像头 {{ alert.camera_id }}</span>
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

    <!-- 告警弹窗 -->
    <AlertDialog v-model:visible="alertDialogVisible" :event="currentAlert" @confirm="handleAlertConfirm" />

    <!-- 添加摄像头对话框 -->
    <el-dialog v-model="addCameraDialogVisible" title="添加摄像头" width="550px">
      <el-form :model="cameraForm" label-width="100px">
        <el-form-item label="输入类型">
          <el-radio-group v-model="cameraForm.inputType">
            <el-radio value="rtsp">RTSP视频流</el-radio>
            <el-radio value="file">本地视频文件</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="摄像头ID">
          <el-input-number v-model="cameraForm.cameraId" :min="1" />
        </el-form-item>
        <el-form-item v-if="cameraForm.inputType === 'rtsp'" label="RTSP地址">
          <el-input v-model="cameraForm.rtspUrl" placeholder="rtsp://username:password@ip:port/path" />
        </el-form-item>
        <el-form-item v-else label="视频文件">
          <el-select
            v-model="cameraForm.videoFile"
            placeholder="请选择视频文件"
            filterable
            style="width: 100%"
            @change="handleVideoFileChange"
          >
            <el-option
              v-for="video in availableVideos"
              :key="video.filename"
              :label="`${video.filename} (${formatFileSize(video.size)})`"
              :value="video.filename"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="位置描述">
          <el-input v-model="cameraForm.location" placeholder="如：教学楼一楼" />
        </el-form-item>
        <el-form-item label="自动启动">
          <el-switch v-model="cameraForm.autoStart" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="addCameraDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSaveCamera" :loading="saving">确定</el-button>
      </template>
    </el-dialog>
  </AppLayout>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  Monitor, VideoPlay, Warning, Connection, CircleClose, Plus, View
} from '@element-plus/icons-vue'
import AppLayout from '@/components/common/AppLayout.vue'
import VideoStream from '@/components/monitor/VideoStream.vue'
import AlertDialog from '@/components/common/AlertDialog.vue'
import { getStreamStatus, listVideoFiles } from '@/api/stream'
import { getLatestEvents, getTodayAlerts } from '@/api/event'
import { healthCheck } from '@/api/system'
import {
  formatRelativeTime,
  getAnomalyTypeTagType,
  formatConfidence
} from '@/utils/format'
import {
  CAMERA_CONFIG,
  ANOMALY_TYPE_OPTIONS,
  TIMER_CONFIG,
  getAnomalyTypeLevel
} from '@/constants'

// 格式化文件大小
const formatFileSize = (bytes) => {
  if (bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i]
}

const router = useRouter()

// 视频流配置（使用常量）
const streams = ref([...CAMERA_CONFIG.defaultCameras])
const maxStreams = CAMERA_CONFIG.MAX_STREAMS
const streamRefs = ref([])

// 状态
const activeStreamCount = ref(0)
const todayAlerts = ref(0)
const isSystemOnline = ref(true)
const recentAlerts = ref([])
const unreadAlerts = ref(0)

// 告警弹窗
const alertDialogVisible = ref(false)
const currentAlert = ref(null)

// 添加摄像头对话框
const addCameraDialogVisible = ref(false)
const cameraForm = ref({
  cameraId: streams.value.length + 1,
  inputType: 'rtsp',  // rtsp 或 file
  rtspUrl: '',
  videoFile: '',
  location: '',
  autoStart: false
})
const saving = ref(false)
const availableVideos = ref([])

// 计算属性
const streamCount = computed(() => streams.value.length)

// 获取告警级别（使用常量）
const getAlertLevel = getAnomalyTypeLevel

// 视频流启动
const handleStreamStarted = (cameraId) => {
  activeStreamCount.value++
}

// 视频流停止
const handleStreamStopped = (cameraId) => {
  activeStreamCount.value--
}

// 视频流错误
const handleStreamError = ({ cameraId, error }) => {
  ElMessage.error(`摄像头 ${cameraId} 错误: ${error}`)
}

// 处理异常事件
const handleAnomaly = (event) => {
  currentAlert.value = event
  alertDialogVisible.value = true
  unreadAlerts.value++
  // 更新视频流组件的异常显示
  const streamRef = streamRefs.value.find(ref => ref?.cameraId === event.camera_id)
  if (streamRef) {
    streamRef.setLastAnomaly(event)
  }
}

// 查看告警详情
const handleViewAlert = (alert) => {
  currentAlert.value = alert
  alertDialogVisible.value = true
}

// 确认告警处理
const handleAlertConfirm = () => {
  unreadAlerts.value = Math.max(0, unreadAlerts.value - 1)
}

// 添加摄像头
const handleAddCamera = async () => {
  if (streams.value.length >= maxStreams) {
    ElMessage.warning('最多支持4路视频流')
    return
  }

  // 加载可用视频文件列表
  try {
    const response = await listVideoFiles()
    availableVideos.value = response?.data || []
  } catch (error) {
    console.warn('获取视频列表失败:', error)
    availableVideos.value = []
  }

  addCameraDialogVisible.value = true
}

// 视频文件选择改变
const handleVideoFileChange = (filename) => {
  // 自动填充位置描述
  if (filename && !cameraForm.value.location) {
    cameraForm.value.location = `视频文件: ${filename}`
  }
}

// 保存摄像头配置
const handleSaveCamera = async () => {
  const form = cameraForm.value

  // 验证
  if (form.inputType === 'rtsp' && !form.rtspUrl) {
    ElMessage.warning('请输入RTSP地址')
    return
  }
  if (form.inputType === 'file' && !form.videoFile) {
    ElMessage.warning('请选择视频文件')
    return
  }

  saving.value = true

  try {
    // 构造 source 参数
    let source = form.rtspUrl
    let isVideoFile = false
    let videoFile = ''

    if (form.inputType === 'file') {
      source = `D:/Desktop/ClaudeCode/${form.videoFile}`
      isVideoFile = true
      videoFile = form.videoFile
    }

    // 添加到流列表
    streams.value.push({
      id: form.cameraId,
      cameraId: form.cameraId,
      rtspUrl: form.rtspUrl || '',  // 兼容性保留
      source: source,
      location: form.location,
      autoStart: form.autoStart,
      isVideoFile: isVideoFile,
      videoFile: videoFile
    })

    addCameraDialogVisible.value = false

    // 如果设置为自动启动，立即启动
    if (form.autoStart) {
      // 等待组件渲染后触发自动启动
      setTimeout(() => {
        const streamRef = streamRefs.value.find(ref => ref?.cameraId === form.cameraId)
        if (streamRef) {
          streamRef.startStream()
        }
      }, 100)
    }

    ElMessage.success(isVideoFile ? '视频检测添加成功' : '摄像头添加成功')
  } catch (error) {
    ElMessage.error('添加失败: ' + (error.message || '未知错误'))
    console.error(error)
  } finally {
    saving.value = false
  }
}

// 跳转到历史查询页面
const goToHistory = () => {
  router.push('/history')
}

// 检查系统健康状态
const checkSystemHealth = async () => {
  try {
    await healthCheck()
    isSystemOnline.value = true
  } catch (error) {
    isSystemOnline.value = false
  }
}

// 刷新最新告警
const refreshAlerts = async () => {
  try {
    const response = await getLatestEvents(10)
    recentAlerts.value = response?.data || []
  } catch (error) {
    console.warn('获取最新告警失败:', error)
  }
}

// 刷新今日告警统计
const refreshTodayAlerts = async () => {
  try {
    const response = await getTodayAlerts()
    todayAlerts.value = response?.data?.length || 0
  } catch (error) {
    console.warn('获取今日告警统计失败:', error)
  }
}

// 刷新流状态
const refreshStreamStatus = async () => {
  try {
    const response = await getStreamStatus()
    // 根据返回的数据更新状态
    if (response?.data) {
      // 后端返回的是数组，统计运行中的流
      activeStreamCount.value = response.data.filter(s => s.status === 'running').length
    }
  } catch (error) {
    console.warn('获取流状态失败:', error)
  }
}

// 定时器
let healthTimer = null
let alertsTimer = null

// 页面加载
onMounted(() => {
  checkSystemHealth()
  refreshAlerts()
  refreshTodayAlerts()
  refreshStreamStatus()

  // 定时检查系统健康状态
  healthTimer = setInterval(checkSystemHealth, TIMER_CONFIG.healthCheck)

  // 定时刷新告警
  alertsTimer = setInterval(() => {
    refreshAlerts()
    refreshTodayAlerts()
    refreshStreamStatus()
  }, TIMER_CONFIG.refreshAlerts)
})

// 页面卸载
onUnmounted(() => {
  if (healthTimer) clearInterval(healthTimer)
  if (alertsTimer) clearInterval(alertsTimer)
})
</script>

<style lang="scss" scoped>
.monitor-page {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: #f5f7fa;
}

.monitor-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 24px;
  height: 64px;
  background: #fff;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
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
}

.status-value.online {
  color: var(--success-color);
}

.status-value.offline {
  color: var(--danger-color);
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

  &:hover {
    background: #f5f7fa;
    color: var(--primary-color);
  }

  &.active {
    background: var(--primary-color);
    color: #fff;
  }
}

.monitor-main {
  flex: 1;
  padding: 24px;
  display: grid;
  grid-template-columns: 1fr 320px;
  gap: 24px;
  overflow: hidden;
}

.stream-section {
  display: flex;
  flex-direction: column;
  background: #fff;
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  overflow: hidden;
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

.stream-grid {
  display: grid;
  flex: 1;
  gap: 16px;
  overflow-y: auto;

  &.grid-1 {
    grid-template-columns: 1fr;
  }

  &.grid-2 {
    grid-template-columns: repeat(2, 1fr);
  }

  &.grid-3,
  &.grid-4 {
    grid-template-columns: repeat(2, 1fr);
  }
}

.add-camera-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  border: 2px dashed var(--border-light);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
  aspect-ratio: 16 / 9;

  &:hover {
    border-color: var(--primary-color);
    background: #f5f7fa;

    .add-icon {
      color: var(--primary-color);
    }
  }
}

.add-icon {
  color: var(--text-placeholder);
  transition: all 0.3s;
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

// 响应式布局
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
