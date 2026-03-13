/**
 * Vue 3前端API调用示例
 *
 * 将此文件复制到Vue 3项目的src/api目录使用
 */

import axios from 'axios'

const request = axios.create({
  baseURL: 'http://localhost:5000/api',
  timeout: 60000
})

// ========== 视频流相关 ==========

/**
 * 启动视频流检测
 * @param {number} cameraId 摄像头ID
 * @param {string} rtspUrl RTSP地址
 * @param {string} location 位置描述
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
 */
export function stopStream(cameraId) {
  return request.post(`/stream/${cameraId}/stop`)
}

/**
 * 获取视频流URL（用于img或video标签）
 * @param {number} cameraId 摄像头ID
 */
export function getStreamUrl(cameraId) {
  return `http://localhost:5000/api/stream/${cameraId}/feed`
}

/**
 * 获取所有视频流状态
 */
export function getStreamStatus() {
  return request.get('/stream/status')
}

// ========== 事件相关 ==========

/**
 * 查询异常事件
 * @param {object} params 查询参数
 */
export function getEvents(params = {}) {
  return request.get('/events', { params })
}

/**
 * 获取事件详情
 * @param {number} eventId 事件ID
 */
export function getEvent(eventId) {
  return request.get(`/events/${eventId}`)
}

// ========== 系统相关 ==========

/**
 * 获取系统信息
 */
export function getSystemInfo() {
  return request.get('/info')
}

export default {
  startStream,
  stopStream,
  getStreamUrl,
  getStreamStatus,
  getEvents,
  getEvent,
  getSystemInfo
}
