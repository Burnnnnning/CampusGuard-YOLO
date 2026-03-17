import http from './index';

/**
 * 查询异常事件
 * @param {Object} params 查询参数
 * @param {number} params.camera_id 摄像头ID（可选）
 * @param {string} params.anomaly_type 事件类型（可选）
 * @param {string} params.start_time 开始时间 ISO格式（可选）
 * @param {string} params.end_time 结束时间 ISO格式（可选）
 * @param {number} params.limit 返回数量限制（可选）
 * @param {number} params.offset 分页偏移量（可选）
 * @returns {Promise}
 */
export function getEvents(params = {}) {
    return http.get('/events', { params });
}

/**
 * 获取事件详情
 * @param {number} eventId 事件ID
 * @returns {Promise}
 */
export function getEvent(eventId) {
    return http.get(`/events/${eventId}`);
}

/**
 * 获取最新事件（用于实时告警检测）
 * @param {number} limit 返回数量，默认5条
 * @returns {Promise}
 */
export function getLatestEvents(limit = 5) {
    return http.get('/events', { params: { limit } });
}

/**
 * 根据时间范围获取事件
 * @param {string} startTime 开始时间
 * @param {string} endTime 结束时间
 * @param {Object} otherParams 其他查询参数
 * @returns {Promise}
 */
export function getEventsByTimeRange(startTime, endTime, otherParams = {}) {
    return http.get('/events', {
        params: {
            start_time: startTime,
            end_time: endTime,
            ...otherParams
        }
    });
}

/**
 * 获取今日告警统计
 * @returns {Promise}
 */
export function getTodayAlerts() {
    const today = new Date();
    const startOfDay = new Date(today.setHours(0, 0, 0, 0)).toISOString();
    const endOfDay = new Date(today.setHours(23, 59, 59, 999)).toISOString();
    return getEventsByTimeRange(startOfDay, endOfDay);
}
