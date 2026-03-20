<template>
  <div class="video-stream-card" :class="{ 'is-active': isRunning, 'is-error': hasError }">
    <div class="stream-header">
      <div class="camera-info">
        <el-icon class="camera-icon"><VideoCamera /></el-icon>
        <span class="camera-name">{{ location || '默认摄像头' }}</span>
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
          :type="isRunning ? 'danger' : 'primary'"
          :icon="isRunning ? VideoPause : VideoPlay"
          :loading="isLoading"
          size="small"
          @click="toggleStream"
        >
          {{ isRunning ? '停止' : '启动' }}
        </el-button>
      </div>
    </div>

    <div class="stream-content">
      <div v-if="isRunning" class="video-wrapper">
        <img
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
  </div>
</template>

<script setup>
import { ref, computed, watch, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import {
  VideoCamera, VideoPlay, VideoPause, Warning, CircleClose
} from '@element-plus/icons-vue'
import {
  startStream as apiStartStream,
  stopStream as apiStopStream,
  getStreamUrl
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

const emit = defineEmits(['started', 'stopped', 'anomaly', 'error'])

const isRunning = ref(false)
const isLoading = ref(false)
const hasError = ref(false)
const errorMessage = ref('')
const fps = ref(0)
const lastAnomaly = ref(null)
let fpsTimer = null
let frameCount = 0
let lastFrameTime = Date.now()

const streamUrl = computed(() => {
  return getStreamUrl()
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
    await apiStartStream(props.source, props.location, props.sourceType)

    isRunning.value = true
    isLoading.value = false
    emit('started')

    if (props.sourceType === 'rtsp') {
      startFpsCounter()
    }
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
    await apiStopStream()

    if (props.sourceType === 'rtsp') {
      stopFpsCounter()
    }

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

const onStreamLoad = () => {
  hasError.value = false
  errorMessage.value = ''
  frameCount++
}

const onStreamError = () => {
  hasError.value = true
  errorMessage.value = '视频流加载失败'
  emit('error', { error: errorMessage.value })
}

const startFpsCounter = () => {
  frameCount = 0
  lastFrameTime = Date.now()
  fpsTimer = setInterval(() => {
    const now = Date.now()
    const elapsed = (now - lastFrameTime) / 1000
    fps.value = elapsed > 0 ? Math.round(frameCount / elapsed) : 0
    frameCount = 0
    lastFrameTime = now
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
  setLastAnomaly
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
  justify-content: space-between;
  align-items: center;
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

.camera-name {
  font-weight: 500;
  color: var(--text-primary);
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
</style>
