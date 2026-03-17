import http from './index';

/**
 * 获取系统信息
 * @returns {Promise}
 */
export function getSystemInfo() {
    return http.get('/info');
}

/**
 * 健康检查
 * @returns {Promise}
 */
export function healthCheck() {
    return http.get('/health');
}

/**
 * 获取系统统计信息
 * @returns {Promise}
 */
export function getSystemStats() {
    return http.get('/stats');
}
