<template>
  <div class="video-stream-card" :class="{ 'is-active': isRunning, 'is-error': hasError }">
    <div class="stream-header">
      <div class="camera-info">
        <el-icon class="camera-icon"><VideoCamera /></el-icon>
        <span class="camera-name">{{ displayName }}</span>
        <el-tag
          :type="statusTagType"
          size="small"
          effect="plain"
          class="status-tag"
        >
          {{ statusText }}
        </el-tag>
        <el-tag
          v-if="sourceType"
          :type="sourceType === 'rtsp' ? 'warning' : 'success'"
          size="small"
          effect="plain"
        >
          {{ sourceType === 'rtsp' ? 'RTSP流' : '视频文件' }}
        </el-tag>
      </div>
      <div class="stream-actions">
        <el-button
          type="default"
          :icon="Edit"
          size="small"
          @click="openEditDialog"
        >
          编辑
        </el-button>
        <el-button
          type="danger"
          :icon="Delete"
          size="small"
          plain
          @click="handleDelete"
        >
          删除
        </el-button>
        <el-button
          :type="isRunning ? 'danger' : 'primary'"
          :icon="isRunning ? VideoPause : VideoPlay"
          :loading="isLoading"
          size="small"
          @click="toggleStream"
        >
          {{ isRunning ? '停止' : '启动' }}
        </el-button>
        <el-button
          type="default"
          size="small"
          :disabled="!isRunning"
          :icon="detectionEnabled ? VideoCamera : VideoPause"
          @click="handleToggleDetection"
        >
          {{ detectionEnabled ? '检测中' : '仅视频' }}
        </el-button>
        <el-button
          type="default"
          :icon="FullScreen"
          size="small"
          :disabled="!isRunning"
          @click="toggleFullscreen"
        >
          放大
        </el-button>
      </div>
    </div>

    <div class="stream-content">
      <div v-if="isRunning" class="video-wrapper">
        <img
          :id="`video-${cameraId}`"
          :src="streamUrl"
          alt="实时画面"
          class="video-feed"
          @load="onStreamLoad"
          @error="onStreamError"
        />
        <div v-if="showFps" class="fps-counter">FPS: {{ fps }}</div>
        <div v-if="showOverlay && lastAnomaly" class="anomaly-overlay">
          <el-tag type="danger" size="large" effect="dark">
            <el-icon><Warning /></el-icon>
            {{ lastAnomaly.anomaly_type }}
          </el-tag>
        </div>
      </div>
      <div v-else class="placeholder">
        <el-icon class="placeholder-icon"><VideoCamera /></el-icon>
        <p>{{ placeholderText }}</p>
      </div>
    </div>

    <div v-if="errorMessage" class="error-message">
      <el-icon><CircleClose /></el-icon>
      {{ errorMessage }}
    </div>

    <!-- 编辑对话框 -->
    <el-dialog
      v-model="editDialogVisible"
      title="编辑摄像头配置"
      width="500px"
      :close-on-click-modal="false"
    >
      <el-form :model="editForm" label-width="100px">
        <el-form-item label="摄像头ID">
          <el-input v-model="editForm.cameraId" disabled placeholder="摄像头ID" />
        </el-form-item>
        <el-form-item label="摄像头名称">
          <el-input v-model="editForm.cameraName" placeholder="请输入摄像头名称" />
        </el-form-item>
        <el-form-item label="摄像头位置">
          <el-input v-model="editForm.location" placeholder="请输入摄像头所在位置" />
        </el-form-item>
        <el-form-item label="视频源类型">
          <el-radio-group v-model="editForm.sourceType">
            <el-radio value="file">视频文件</el-radio>
            <el-radio value="rtsp">RTSP流</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item
          :label="editForm.sourceType === 'rtsp' ? 'RTSP地址' : '视频文件路径'"
        >
          <el-input
            v-model="editForm.source"
            :placeholder="editForm.sourceType === 'rtsp' ? 'rtsp://...' : '请输入视频文件路径'"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="isSaving" @click="saveConfig">
          保存
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, watch, onUnmounted, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import {
  VideoCamera, VideoPlay, VideoPause, Warning, CircleClose, Edit, Delete, FullScreen
} from '@element-plus/icons-vue'
import {
  startStream as apiStartStream,
  stopStream as apiStopStream,
  getStreamUrl,
  getStreamStatus,
  updateCamera,
  toggleDetection
} from '@/api/stream'

const props = defineProps({
  source: {
    type: String,
    default: ''
  },
  location: {
    type: String,
    default: ''
  },
  cameraId: {
    type: Number,
    default: 1
  },
  cameraName: {
    type: String,
    default: ''
  },
  autoStart: {
    type: Boolean,
    default: false
  },
  showFps: {
    type: Boolean,
    default: true
  },
  showOverlay: {
    type: Boolean,
    default: true
  },
  sourceType: {
    type: String,
    default: 'file',
    validator: (value) => ['rtsp', 'file'].includes(value)
  }
})

const emit = defineEmits(['started', 'stopped', 'anomaly', 'error', 'configUpdated', 'delete'])

const isRunning = ref(false)
const isSaving = ref(false)
const editDialogVisible = ref(false)
const editForm = ref({
  cameraId: '',
  cameraName: '',
  location: '',
  source: '',
  sourceType: 'file'
})
const isLoading = ref(false)
const hasError = ref(false)
const errorMessage = ref('')
const fps = ref(0)
const lastAnomaly = ref(null)
const detectionEnabled = ref(true)
let fpsTimer = null

const streamUrl = computed(() => {
  return getStreamUrl(props.cameraId)
})

const displayName = computed(() => {
  if (props.cameraName && props.location) {
    return `${props.cameraName} - ${props.location}`
  }
  return props.cameraName || props.location || '默认摄像头'
})

const statusText = computed(() => {
  if (hasError.value) return '错误'
  if (isLoading.value) return '启动中...'
  if (isRunning.value) return '运行中'
  return '已停止'
})

const statusTagType = computed(() => {
  if (hasError.value) return 'danger'
  if (isLoading.value) return 'warning'
  if (isRunning.value) return 'success'
  return 'info'
})

const placeholderText = computed(() => {
  if (props.source) {
    return '点击启动按钮开始检测'
  }
  return '请先配置视频源'
})

const startStream = async () => {
  if (!props.source) {
    ElMessage.warning('请先配置视频源')
    return
  }

  isLoading.value = true
  hasError.value = false
  errorMessage.value = ''

  try {
    await apiStartStream(props.source, props.location, props.sourceType, props.cameraId)

    isRunning.value = true
    isLoading.value = false
    emit('started')

    startFpsCounter()
  } catch (error) {
    isLoading.value = false
    hasError.value = true
    errorMessage.value = error.message || '启动失败'
    emit('error', { error: errorMessage.value })
    ElMessage.error(errorMessage.value)
  }
}

const stopStream = async () => {
  try {
    await apiStopStream(props.cameraId)

    stopFpsCounter()

    isRunning.value = false
    hasError.value = false
    errorMessage.value = ''
    emit('stopped')
  } catch (error) {
    ElMessage.error('停止失败: ' + error.message)
  }
}

const toggleStream = () => {
  if (isRunning.value) {
    stopStream()
  } else {
    startStream()
  }
}

const toggleFullscreen = () => {
  const videoElement = document.getElementById(`video-${props.cameraId}`)
  if (videoElement && videoElement.requestFullscreen) {
    if (document.fullscreenElement) {
      document.exitFullscreen()
    } else {
      videoElement.requestFullscreen()
    }
  }
}

const handleDelete = () => {
  emit('delete')
}

const handleToggleDetection = async () => {
  try {
    const response = await toggleDetection()
    if (response.data) {
      detectionEnabled.value = response.data.detection_enabled
    }
    ElMessage.success(detectionEnabled.value ? 'YOLO检测已开启' : '已关闭YOLO检测，仅显示视频')
  } catch (error) {
    ElMessage.error('切换检测状态失败: ' + (error.message || '未知错误'))
  }
}

const openEditDialog = () => {
  editForm.value = {
    cameraId: props.cameraId,
    cameraName: props.cameraName || '',
    location: props.location || '',
    source: props.source || '',
    sourceType: props.sourceType || 'file'
  }
  editDialogVisible.value = true
}

const saveConfig = async () => {
  if (!editForm.value.source) {
    ElMessage.warning('请输入视频源')
    return
  }

  isSaving.value = true
  try {
    await updateCamera(props.cameraId, {
      name: editForm.value.cameraName,
      location: editForm.value.location,
      url: editForm.value.source,
      source_type: editForm.value.sourceType
    })

    editDialogVisible.value = false
    emit('configUpdated', {
      cameraName: editForm.value.cameraName,
      location: editForm.value.location,
      source: editForm.value.source,
      sourceType: editForm.value.sourceType
    })
    ElMessage.success('配置已更新')
  } catch (error) {
    ElMessage.error('配置更新失败: ' + (error.message || '未知错误'))
  } finally {
    isSaving.value = false
  }
}

const onStreamLoad = () => {
  hasError.value = false
  errorMessage.value = ''
}

const onStreamError = () => {
  hasError.value = true
  errorMessage.value = '视频流加载失败'
  emit('error', { error: errorMessage.value })
}

const startFpsCounter = () => {
  fps.value = 0
  fpsTimer = setInterval(async () => {
    try {
      const response = await getStreamStatus(props.cameraId)
      if (response.data && response.data.fps !== undefined) {
        fps.value = response.data.fps
      }
    } catch (error) {
      console.error('获取FPS失败:', error)
    }
  }, 1000)
}

const stopFpsCounter = () => {
  if (fpsTimer) {
    clearInterval(fpsTimer)
    fpsTimer = null
  }
  fps.value = 0
}

const setLastAnomaly = (anomaly) => {
  lastAnomaly.value = anomaly
}

defineExpose({
  startStream,
  stopStream,
  setLastAnomaly,
  isRunning
})

const checkStreamStatus = async () => {
  try {
    const response = await getStreamStatus(props.cameraId)
    if (response?.data?.is_running) {
      isRunning.value = true
      detectionEnabled.value = response.data.detection_enabled !== false
      startFpsCounter()
      emit('started')
    }
  } catch (error) {
    console.warn('检查流状态失败:', error)
  }
}

onMounted(() => {
  checkStreamStatus()
})

watch(() => props.autoStart, (newVal) => {
  if (newVal && !isRunning.value) {
    startStream()
  }
}, { immediate: true })

onUnmounted(() => {
  stopFpsCounter()
})
</script>

<style lang="scss" scoped>
.video-stream-card {
  background: #fff;
  border-radius: 8px;
  overflow: hidden;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  transition: all 0.3s;
  border: 2px solid transparent;

  &.is-active {
    border-color: var(--success-color);
  }

  &.is-error {
    border-color: var(--danger-color);
  }
}

.stream-header {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px 16px;
  background: #f8f9fa;
  border-bottom: 1px solid var(--border-light);
}

.camera-info {
  display: flex;
  align-items: center;
  gap: 8px;
}

.camera-icon {
  font-size: 18px;
  color: var(--primary-color);
}

.camera-id {
  font-weight: 500;
  color: var(--text-primary);
}

.camera-name {
  font-weight: 500;
  color: var(--text-primary);
}

.stream-actions {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.status-tag {
  margin-left: 8px;
}

.stream-content {
  position: relative;
  width: 100%;
  aspect-ratio: 16 / 9;
  background: #000;
}

.video-wrapper {
  position: relative;
  width: 100%;
  height: 100%;
}

.video-feed {
  width: 100%;
  height: 100%;
  object-fit: contain;
  background: #000;
  will-change: contents;
}

.fps-counter {
  position: absolute;
  top: 8px;
  right: 8px;
  background: rgba(0, 0, 0, 0.6);
  color: #fff;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-family: monospace;
}

.anomaly-overlay {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  animation: pulse 1.5s infinite;
}

@keyframes pulse {
  0%, 100% {
    transform: translate(-50%, -50%) scale(1);
  }
  50% {
    transform: translate(-50%, -50%) scale(1.1);
  }
}

.placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 100%;
  color: var(--text-secondary);
}

.placeholder-icon {
  font-size: 48px;
  margin-bottom: 12px;
  opacity: 0.5;
}

.placeholder p {
  font-size: 14px;
}

.error-message {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 16px;
  background: #fef0f0;
  color: var(--danger-color);
  font-size: 13px;
}

:fullscreen .video-feed {
  object-fit: contain;
  background: #000;
}
</style>
