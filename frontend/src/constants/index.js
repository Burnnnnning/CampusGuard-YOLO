/**
 * 常量配置文件 - 单摄像头模式
 */

export const APP_CONFIG = {
  TITLE: import.meta.env.VITE_APP_TITLE || 'YOLO监控系统',
  API_BASE_URL: import.meta.env.VITE_API_BASE_URL || '/api'
}

export const CAMERA_CONFIG = {
  DEFAULT_CAMERA: {
    cameraId: 1,
    source: 'videos/video01.mp4',
    location: '默认摄像头',
    sourceType: 'file',
    videoFile: 'video01.mp4'
  }
}

export const ANOMALY_TYPES = {
  fall: {
    value: '摔倒',
    label: '摔倒',
    tagType: 'danger',
    level: 'critical',
    levelText: '严重告警'
  },
  crowd: {
    value: '人群聚集',
    label: '人群聚集',
    tagType: 'warning',
    level: 'high',
    levelText: '重要告警'
  }
}

export const ANOMALY_TYPE_OPTIONS = Object.values(ANOMALY_TYPES).map(type => ({
  label: type.label,
  value: type.value
}))

export const ALERT_LEVELS = {
  critical: {
    value: 'critical',
    label: '严重',
    icon: 'WarningFilled',
    color: '#f56c6c'
  },
  high: {
    value: 'high',
    label: '重要',
    icon: 'WarningFilled',
    color: '#e6a23c'
  },
  medium: {
    value: 'medium',
    label: '一般',
    icon: 'InfoFilled',
    color: '#909399'
  }
}

export const PAGINATION_CONFIG = {
  pageSizes: [10, 20, 50, 100],
  defaultPageSize: 20,
  defaultPage: 1
}

export const TIMER_CONFIG = {
  healthCheck: 30000,
  refreshAlerts: 5000
}

export const CONFIDENCE_CONFIG = {
  high: 0.8,
  medium: 0.6,
  min: 0,
  max: 1
}

export const SOURCE_TYPES = {
  rtsp: {
    value: 'rtsp',
    label: 'RTSP流',
    tagType: 'warning'
  },
  file: {
    value: 'file',
    label: '视频文件',
    tagType: 'success'
  }
}

export function getAnomalyTypeConfig(type) {
  return Object.values(ANOMALY_TYPES).find(t => t.value === type) || {
    label: type,
    tagType: 'info',
    level: 'medium',
    levelText: '一般告警'
  }
}

export function getAnomalyTypeLevel(type) {
  return getAnomalyTypeConfig(type).level
}

export function getAnomalyTypeTagType(type) {
  return getAnomalyTypeConfig(type).tagType
}

export function getConfidenceColor(confidence) {
  if (confidence >= CONFIDENCE_CONFIG.high) return '#67c23a'
  if (confidence >= CONFIDENCE_CONFIG.medium) return '#e6a23c'
  return '#f56c6c'
}

export function isHighConfidence(confidence) {
  return confidence >= CONFIDENCE_CONFIG.high
}

export function getSourceTypeConfig(sourceType) {
  return SOURCE_TYPES[sourceType] || SOURCE_TYPES.file
}
