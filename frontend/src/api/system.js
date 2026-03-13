import request from './index'

/**
 * 获取系统信息
 * @returns {Promise}
 */
export function getSystemInfo() {
  return request.get('/info')
}

/**
 * 健康检查
 * @returns {Promise}
 */
export function healthCheck() {
  return request.get('/health')
}

/**
 * 获取系统统计信息
 * @returns {Promise}
 */
export function getSystemStats() {
  return request.get('/stats')
}
