import request from './index'

/**
 * 启动视频流检测
 * @param {number} cameraId 摄像头ID
 * @param {string} rtspUrl RTSP地址
 * @param {string} location 位置描述
 * @returns {Promise}
 */
export function startStream(cameraId, rtspUrl, location) {
  return request.post('/stream/start', {
    camera_id: cameraId,
    rtsp_url: rtspUrl,
    location: location
  })
}

/**
 * 停止视频流
 * @param {number} cameraId 摄像头ID
 * @returns {Promise}
 */
export function stopStream(cameraId) {
  return request.post(`/stream/${cameraId}/stop`)
}

/**
 * 获取视频流URL（用于img标签播放MJPEG流）
 * @param {number} cameraId 摄像头ID
 * @returns {string} MJPEG流地址
 */
export function getStreamUrl(cameraId) {
  const baseUrl = import.meta.env.VITE_API_BASE_URL?.replace('/api', '') || 'http://localhost:5000'
  return `${baseUrl}/api/stream/${cameraId}/feed`
}

/**
 * 获取所有视频流状态
 * @returns {Promise}
 */
export function getStreamStatus() {
  return request.get('/stream/status')
}

/**
 * 检查指定摄像头的流是否正在运行
 * @param {number} cameraId 摄像头ID
 * @returns {Promise}
 */
export function checkStreamStatus(cameraId) {
  return request.get(`/stream/${cameraId}/status`)
}
