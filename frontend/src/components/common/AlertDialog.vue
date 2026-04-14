<template>
  <el-dialog
    v-model="dialogVisible"
    :title="`异常告警 - ${event?.anomaly_type || '未知'}`"
    width="600px"
    :before-close="handleClose"
    :close-on-click-modal="false"
    :close-on-press-escape="false"
    class="alert-dialog"
  >
    <div v-if="event" class="alert-content">
      <!-- 告警级别指示 -->
      <div class="alert-level" :class="`level-${getAlertLevel()}`">
        <el-icon :size="32"><component :is="getAlertIcon()" /></el-icon>
        <span>{{ getAlertLevelText() }}</span>
      </div>

      <!-- 截图展示 -->
      <div v-if="event.screenshot_path" class="screenshot-container">
        <el-image
          :src="screenshotUrl"
          fit="contain"
          class="screenshot-image"
          :preview-src-list="[screenshotUrl]"
          preview-teleported
        >
          <template #error>
            <div class="image-error">
              <el-icon><Picture /></el-icon>
              <span>截图加载失败</span>
            </div>
          </template>
        </el-image>
      </div>

      <!-- 事件详情 -->
      <el-descriptions :column="2" border class="event-details">
        <el-descriptions-item label="事件ID">{{ event.id }}</el-descriptions-item>
        <el-descriptions-item label="事件类型">
          <el-tag :type="getAnomalyTypeTagType(event.anomaly_type)" size="large">
            {{ event.anomaly_type }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="发生时间">
          {{ formatDateTime(event.created_at) }}
        </el-descriptions-item>
        <el-descriptions-item label="置信度">
          <span :class="{ 'high-confidence': event.confidence >= 0.8 }">
            {{ formatConfidence(event.confidence) }}
          </span>
        </el-descriptions-item>
        <el-descriptions-item label="摄像头" :span="2">
          {{ event.camera_name || '未知摄像头' }} - {{ event.camera_location || '未知位置' }}
        </el-descriptions-item>
        <el-descriptions-item v-if="event.bbox_count" label="检测框数量" :span="2">
          {{ event.bbox_count }}
        </el-descriptions-item>
      </el-descriptions>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">
          <el-icon><Close /></el-icon>
          关闭
        </el-button>
        <el-button type="primary" @click="handleConfirm">
          <el-icon><Select /></el-icon>
          确认处理
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { ElMessage } from 'element-plus'
import {
  WarningFilled,
  CircleCheckFilled,
  InfoFilled,
  Picture,
  Close,
  Select
} from '@element-plus/icons-vue'
import {
  formatDateTime,
  formatConfidence,
  getAnomalyTypeTagType,
  getScreenshotUrl
} from '@/utils/format'

const props = defineProps({
  visible: {
    type: Boolean,
    default: false
  },
  event: {
    type: Object,
    default: null
  }
})

const emit = defineEmits(['update:visible', 'confirm', 'close'])

const dialogVisible = computed({
  get: () => props.visible,
  set: (val) => emit('update:visible', val)
})

const screenshotUrl = computed(() => {
  if (!props.event?.screenshot_path) return ''
  return getScreenshotUrl(props.event.screenshot_path, props.event.id)
})

// 监听对话框打开，播放提示音
watch(() => props.visible, (newVal) => {
  if (newVal && props.event) {
    playAlertSound()
  }
})

// 获取告警级别
const getAlertLevel = () => {
  const type = props.event?.anomaly_type
  if (type === '摔倒') return 'critical'
  if (type === '人群聚集') return 'high'
  return 'medium'
}

// 获取告警级别文本
const getAlertLevelText = () => {
  const level = getAlertLevel()
  const levelMap = {
    critical: '严重告警',
    high: '重要告警',
    medium: '一般告警'
  }
  return levelMap[level] || '未知告警'
}

// 获取告警图标
const getAlertIcon = () => {
  const level = getAlertLevel()
  if (level === 'critical') return WarningFilled
  if (level === 'high') return WarningFilled
  return InfoFilled
}

// 处理关闭
const handleClose = () => {
  dialogVisible.value = false
  emit('update:visible', false)
  emit('close')
}

// 处理确认
const handleConfirm = () => {
  ElMessage.success('告警已确认处理')
  handleClose()
  emit('confirm', props.event)
}

// 播放告警提示音
const playAlertSound = () => {
  try {
    const audio = new Audio('/alert.mp3')
    audio.volume = 0.5
    audio.play().catch(err => {
      console.warn('无法播放告警音效:', err)
    })
  } catch (error) {
    console.warn('告警音效播放失败:', error)
  }
}
</script>

<style lang="scss" scoped>
.alert-dialog {
  :deep(.el-dialog__header) {
    background: linear-gradient(135deg, #f56c6c 0%, #e6a23c 100%);
    color: #fff;
    padding: 16px 20px;

    .el-dialog__title {
      color: #fff;
      font-weight: 600;
    }

    .el-dialog__headerbtn .el-dialog__close {
      color: #fff;
    }
  }
}

.alert-content {
  .alert-level {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 12px;
    padding: 16px;
    margin-bottom: 20px;
    border-radius: 8px;
    font-size: 18px;
    font-weight: 600;

    &.level-critical {
      background: linear-gradient(135deg, #fef0f0 0%, #fde2e2 100%);
      color: #f56c6c;
    }

    &.level-high {
      background: linear-gradient(135deg, #fdf6ec 0%, #faecd8 100%);
      color: #e6a23c;
    }

    &.level-medium {
      background: linear-gradient(135deg, #f4f4f5 0%, #e9e9eb 100%);
      color: #909399;
    }
  }

  .screenshot-container {
    margin-bottom: 20px;

    .screenshot-image {
      width: 100%;
      max-height: 300px;
      border-radius: 8px;
      overflow: hidden;
      background: #f5f7fa;

      :deep(.el-image__inner) {
        width: 100%;
      }
    }

    .image-error {
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      height: 200px;
      color: var(--text-secondary);

      .el-icon {
        font-size: 48px;
        margin-bottom: 8px;
      }
    }
  }

  .event-details {
    .high-confidence {
      color: var(--success-color);
      font-weight: 600;
    }
  }
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}
</style>
