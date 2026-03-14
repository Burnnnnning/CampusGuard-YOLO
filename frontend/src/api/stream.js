import request from './index'

// ========== 视频检测（支持 RTSP 和本地视频文件） ==========

/**
 * 启动视频检测
 * @param {number} cameraId 摄像头ID
 * @param {string} source RTSP地址或视频文件路径
 * @param {string} location 位置描述
 * @param {boolean} isVideoFile 是否为视频文件
 * @returns {Promise}
 */
export function startStream(cameraId, source, location, isVideoFile = false) {
  return request.post('/stream/start', {
    camera_id: cameraId,
    source: source,
    location: location,
    is_video_file: isVideoFile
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
 * 获取视频文件流URL（用于img标签播放MJPEG流）
 * @param {string} videoName 视频文件名
 * @param {number} cameraId 摄像头ID
 * @returns {string} MJPEG流地址
 */
export function getVideoFeedUrl(videoName, cameraId = 0) {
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

/**
 * 列出可用视频文件
 * @param {string} directory 可选，指定目录路径
 * @returns {Promise}
 */
export function listVideoFiles(directory = null) {
  return request.get('/stream/videos/list', { directory })
}

/**
 * 获取指定视频的检测到的异常
 * @param {number} cameraId 摄像头ID
 * @returns {Promise}
 */
export function getVideoAnomalies(cameraId) {
  return request.get(`/stream/videos/${cameraId}/anomalies`)
}

/**
 * 获取模型类别信息
 * @returns {Promise}
 */
export function getModelClasses() {
  return request.get('/stream/model/classes')
}
