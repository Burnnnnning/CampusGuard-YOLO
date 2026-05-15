export const CAMERA_CONFIG = {
  DEFAULT_CAMERA: {
    cameraId: 1,
    source: 'videos/video01.mp4',
    location: '默认摄像头',
    sourceType: 'file',
    videoFile: 'video01.mp4'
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

export function getAnomalyTypeLevel(type) {
  const typeMap = {
    '摔倒': 'critical',
    '人群聚集': 'high'
  }
  return typeMap[type] || 'medium'
}

export function getConfidenceColor(confidence) {
  if (confidence >= 0.8) return '#67c23a'
  if (confidence >= 0.6) return '#e6a23c'
  return '#f56c6c'
}
