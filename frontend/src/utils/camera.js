/**
 * 摄像头相关工具函数
 */
import { CAMERA_CONFIG } from '@/constants'

/**
 * 获取摄像头名称
 * @param {number} cameraId 摄像头ID
 * @returns {string}
 */
export function getCameraName(cameraId) {
  const camera = CAMERA_CONFIG.cameraOptions.find(c => c.id === cameraId)
  return camera ? camera.name : `摄像头 ${cameraId}`
}

/**
 * 获取摄像头配置
 * @param {number} cameraId 摄像头ID
 * @returns {Object|null}
 */
export function getCameraConfig(cameraId) {
  return CAMERA_CONFIG.defaultCameras.find(c => c.id === cameraId) || null
}

/**
 * 获取所有摄像头列表
 * @returns {Array}
 */
export function getAllCameras() {
  return [...CAMERA_CONFIG.cameraOptions]
}

/**
 * 生成下一个可用的摄像头ID
 * @returns {number}
 */
export function getNextCameraId() {
  const maxId = CAMERA_CONFIG.defaultCameras.reduce((max, cam) => Math.max(max, cam.id), 0)
  return maxId + 1
}

/**
 * 验证RTSP地址格式
 * @param {string} rtspUrl RTSP地址
 * @returns {boolean}
 */
export function isValidRtspUrl(rtspUrl) {
  const rtspRegex = /^rtsp:\/\/[a-zA-Z0-9._~%!$&'()*+,;=:@/]+$/
  return rtspRegex.test(rtspUrl)
}
