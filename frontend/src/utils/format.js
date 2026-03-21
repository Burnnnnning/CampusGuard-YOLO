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

/**
 * 获取今天的日期范围
 * @returns {Object} { start, end }
 */
export function getTodayRange() {
  const today = dayjs()
  return {
    start: today.startOf('day').toDate(),
    end: today.endOf('day').toDate()
  }
}

/**
 * 获取最近7天的日期范围
 * @returns {Object} { start, end }
 */
export function getLast7DaysRange() {
  return {
    start: dayjs().subtract(7, 'day').startOf('day').toDate(),
    end: dayjs().endOf('day').toDate()
  }
}

/**
 * 格式化置信度为百分比
 * @param {number} confidence 置信度 0-1
 * @returns {string}
 */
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

/**
 * 获取异常类型颜色
 * @param {string} type 异常类型（中文）
 * @returns {string} 颜色值
 */
export function getAnomalyTypeColor(type) {
  const colorMap = {
    '摔倒': '#F56C6C',
    '人群聚集': '#E6A23C'
  }
  return colorMap[type] || '#909399'
}

/**
 * 获取事件截图URL
 * @param {string} path 截图路径（未使用，保留参数兼容性）
 * @param {number} eventId 事件ID
 * @returns {string}
 */
export function getScreenshotUrl(path, eventId) {
  if (!eventId) return ''
  const baseUrl = import.meta.env.VITE_API_BASE_URL?.replace('/api', '') || 'http://localhost:5000'
  return `${baseUrl}/api/events/${eventId}/screenshot`
}

/**
 * 防抖函数
 * @param {Function} fn 要执行的函数
 * @param {number} delay 延迟时间
 * @returns {Function}
 */
export function debounce(fn, delay = 300) {
  let timer = null
  return function (...args) {
    if (timer) clearTimeout(timer)
    timer = setTimeout(() => {
      fn.apply(this, args)
    }, delay)
  }
}

/**
 * 节流函数
 * @param {Function} fn 要执行的函数
 * @param {number} interval 间隔时间
 * @returns {Function}
 */
export function throttle(fn, interval = 300) {
  let lastTime = 0
  return function (...args) {
    const now = Date.now()
    if (now - lastTime >= interval) {
      fn.apply(this, args)
      lastTime = now
    }
  }
}
