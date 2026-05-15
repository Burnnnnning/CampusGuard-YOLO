import http from './index';

/**
 * 查询异常事件
 * @param {Object} params 查询参数
 * @param {number} params.camera_id 摄像头ID（可选）
 * @param {string} params.anomaly_type 事件类型（可选）
 * @param {string} params.start_time 开始时间 ISO格式（可选）
 * @param {string} params.end_time 结束时间 ISO格式（可选）
 * @param {number} params.page 页码（默认1）
 * @param {number} params.page_size 每页数量（默认20）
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
 * 获取最近事件
 * @param {number} limit 返回数量，默认10条
 * @returns {Promise}
 */
export function getRecentEvents(limit = 10) {
    return http.get('/events/recent', { params: { limit } });
}

/**
 * 获取最新事件（别名）
 * @param {number} limit 返回数量，默认10条
 * @returns {Promise}
 */
export function getLatestEvents(limit = 10) {
    return getRecentEvents(limit);
}

/**
 * 获取今日告警统计
 * @returns {Promise}
 */
export function getTodayAlerts() {
    return http.get('/alerts/today');
}

/**
 * 更新事件状态
 * @param {number} eventId 事件ID
 * @param {string} status 状态（pending/processed）
 * @returns {Promise}
 */
export function updateEventStatus(eventId, status) {
    return http.put(`/events/${eventId}/status`, { status });
}

/**
 * 获取所有事件类型
 * @returns {Promise}
 */
export function getEventTypes() {
    return http.get('/events/types');
}


