import http from './index';

/**
 * 获取系统信息
 * @returns {Promise}
 */
export function getSystemInfo() {
    return http.get('/system/info');
}

/**
 * 健康检查
 * @returns {Promise}
 */
export function healthCheck() {
    return http.get('/system/health');
}

/**
 * 获取系统统计信息
 * @returns {Promise}
 */
export function getSystemStats() {
    return http.get('/system/statistics');
}

/**
 * 获取系统运行状态
 * @returns {Promise}
 */
export function getSystemStatus() {
    return http.get('/system/status');
}

/**
 * 获取系统配置
 * @returns {Promise}
 */
export function getSystemConfig() {
    return http.get('/system/config');
}

/**
 * 获取数据库状态
 * @returns {Promise}
 */
export function getDatabaseStatus() {
    return http.get('/system/databases/status');
}
