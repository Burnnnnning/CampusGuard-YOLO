/**
 * 常量配置文件
 */

// ============ 应用配置 ============
export const APP_CONFIG = {
  TITLE: import.meta.env.VITE_APP_TITLE || 'YOLO监控系统',
  API_BASE_URL: import.meta.env.VITE_API_BASE_URL || '/api',
  MAX_STREAMS: 4
}

// ============ 摄像头配置 ============
export const CAMERA_CONFIG = {
  defaultCameras: [
    {
      id: 1,
      rtspUrl: 'rtsp://admin:admin@192.168.1.100:554/stream1',
      location: '教学楼一楼',
      autoStart: false
    },
    {
      id: 2,
      rtspUrl: 'rtsp://admin:admin@192.168.1.101:554/stream1',
      location: '食堂',
      autoStart: false
    },
    {
      id: 3,
      rtspUrl: 'rtsp://admin:admin@192.168.1.102:554/stream1',
      location: '操场',
      autoStart: false
    },
    {
      id: 4,
      rtspUrl: 'rtsp://admin:admin@192.168.1.103:554/stream1',
      location: '宿舍区',
      autoStart: false
    }
  ],
  // 摄像头列表选项（用于下拉框）
  cameraOptions: [
    { id: 1, name: '教学楼一楼' },
    { id: 2, name: '食堂' },
    { id: 3, name: '操场' },
    { id: 4, name: '宿舍区' }
  ]
}

// ============ 异常类型配置 ============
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
  },
  fight: {
    value: '打架',
    label: '打架',
    tagType: 'danger',
    level: 'critical',
    levelText: '严重告警'
  },
  intrusion: {
    value: '入侵',
    label: '入侵',
    tagType: 'warning',
    level: 'high',
    levelText: '重要告警'
  }
}

// 异常类型选项（用于下拉框）
export const ANOMALY_TYPE_OPTIONS = Object.values(ANOMALY_TYPES).map(type => ({
  label: type.label,
  value: type.value
}))

// ============ 告警级别配置 ============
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

// ============ 分页配置 ============
export const PAGINATION_CONFIG = {
  pageSizes: [10, 20, 50, 100],
  defaultPageSize: 20,
  defaultPage: 1
}

// ============ 定时器配置 ============
export const TIMER_CONFIG = {
  healthCheck: 30000,    // 30秒 - 系统健康检查
  refreshAlerts: 5000   // 5秒 - 刷新告警
}

// ============ 置信度配置 ============
export const CONFIDENCE_CONFIG = {
  high: 0.8,    // 高置信度阈值
  medium: 0.6,  // 中置信度阈值
  min: 0,       // 最小值
  max: 1        // 最大值
}

// 获取异常类型对应的配置
export function getAnomalyTypeConfig(type) {
  return Object.values(ANOMALY_TYPES).find(t => t.value === type) || {
    label: type,
    tagType: 'info',
    level: 'medium',
    levelText: '一般告警'
  }
}

// 获取异常类型对应的级别
export function getAnomalyTypeLevel(type) {
  return getAnomalyTypeConfig(type).level
}

// 获取异常类型对应的标签类型
export function getAnomalyTypeTagType(type) {
  return getAnomalyTypeConfig(type).tagType
}

// 获取置信度颜色
export function getConfidenceColor(confidence) {
  if (confidence >= CONFIDENCE_CONFIG.high) return '#67c23a'
  if (confidence >= CONFIDENCE_CONFIG.medium) return '#e6a23c'
  return '#f56c6c'
}

// 判断是否为高置信度
export function isHighConfidence(confidence) {
  return confidence >= CONFIDENCE_CONFIG.high
}
