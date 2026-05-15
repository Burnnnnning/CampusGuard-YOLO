import dayjs from 'dayjs'
import relativeTime from 'dayjs/plugin/relativeTime'
import 'dayjs/locale/zh-cn'

dayjs.extend(relativeTime)
dayjs.locale('zh-cn')

/**
 * 格式化日期时间
 * @param {string|Date} date 日期
 * @param {string} format 格式，默认 'YYYY-MM-DD HH:mm:ss'
 * @returns {string}
 */
export function formatDateTime(date, format = 'YYYY-MM-DD HH:mm:ss') {
  if (!date) return '-'
  return dayjs(date).format(format)
}

/**
 * 格式化相对时间
 * @param {string|Date} date 日期
 * @returns {string}
 */
export function formatRelativeTime(date) {
  if (!date) return '-'
  return dayjs(date).fromNow()
}

/**
 * 格式化日期范围
 * @param {Array} range 日期范围 [start, end]
 * @returns {Object} { start_time, end_time }
 */
export function formatDateRange(range) {
  if (!range || range.length !== 2) {
    return { start_time: null, end_time: null }
  }
  return {
    start_time: dayjs(range[0]).startOf('day').format('YYYY-MM-DD HH:mm:ss'),
    end_time: dayjs(range[1]).endOf('day').format('YYYY-MM-DD HH:mm:ss')
  }
}

export function formatConfidence(confidence) {
  if (typeof confidence !== 'number') return '-'
  return `${(confidence * 100).toFixed(1)}%`
}

/**
 * 格式化异常类型标签类型
 * @param {string} type 异常类型（中文）
 * @returns {string} Element Plus tag类型
 */
export function getAnomalyTypeTagType(type) {
  const typeMap = {
    '摔倒': 'danger',
    '人群聚集': 'warning'
  }
  return typeMap[type] || 'info'
}

export function getScreenshotUrl(path, eventId) {
  if (!eventId) return ''
  const baseUrl = import.meta.env.VITE_API_BASE_URL?.replace('/api', '') || 'http://localhost:5000'
  return `${baseUrl}/api/events/${eventId}/screenshot`
}


