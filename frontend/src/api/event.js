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
    return http.get('/alerts/today');
}

/**
 * 删除事件
 * @param {number} eventId 事件ID
 * @returns {Promise}
 */
export function deleteEvent(eventId) {
    return http.delete(`/events/${eventId}`);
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
 * 获取事件截图
 * @param {number} eventId 事件ID
 * @returns {string} 截图URL
 */
export function getEventScreenshotUrl(eventId) {
    const baseUrl = import.meta.env.VITE_API_BASE_URL?.replace('/api', '') || 'http://localhost:5000';
    return `${baseUrl}/api/events/${eventId}/screenshot`;
}

/**
 * 获取事件统计信息
 * @param {number} days 统计天数（默认7）
 * @returns {Promise}
 */
export function getEventStatistics(days = 7) {
    return http.get('/events/statistics', { params: { days } });
}

/**
 * 获取所有事件类型
 * @returns {Promise}
 */
export function getEventTypes() {
    return http.get('/events/types');
}

/**
 * 获取所有事件位置
 * @returns {Promise}
 */
export function getEventLocations() {
    return http.get('/events/locations');
}

/**
 * 获取警报摘要
 * @param {number} hours 统计小时数（默认24）
 * @returns {Promise}
 */
export function getAlertsSummary(hours = 24) {
    return http.get('/alerts/summary', { params: { hours } });
}

/**
 * 导出事件数据
 * @param {Object} params 导出参数
 * @param {string} params.start_time 开始时间
 * @param {string} params.end_time 结束时间
 * @param {string} params.format 导出格式（json, csv）
 * @param {number} params.camera_id 摄像头ID（可选）
 * @param {string} params.anomaly_type 异常类型（可选）
 * @returns {Promise}
 */
export function exportEvents(params) {
    return http.post('/events/export', params);
}
