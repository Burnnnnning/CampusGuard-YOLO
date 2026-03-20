/**
 * 摄像头相关工具函数 - 单摄像头模式
 */
import { CAMERA_CONFIG } from '@/constants'

/**
 * 获取摄像头名称
 * @returns {string}
 */
export function getCameraName() {
  return CAMERA_CONFIG.DEFAULT_CAMERA.location || '默认摄像头'
}

/**
 * 获取摄像头配置
 * @returns {Object}
 */
export function getCameraConfig() {
  return CAMERA_CONFIG.DEFAULT_CAMERA
}

/**
 * 获取摄像头源
 * @returns {string}
 */
export function getCameraSource() {
  return CAMERA_CONFIG.DEFAULT_CAMERA.source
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

/**
 * 验证视频文件路径
 * @param {string} path 文件路径
 * @returns {boolean}
 */
export function isValidVideoPath(path) {
  const videoExtensions = ['.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv']
  const ext = path.toLowerCase().slice(path.lastIndexOf('.'))
  return videoExtensions.includes(ext)
}
