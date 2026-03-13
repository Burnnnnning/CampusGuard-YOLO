<template>
  <div class="history-page">
    <!-- 顶部导航栏 -->
    <header class="history-header">
      <div class="header-left">
        <el-icon class="logo-icon" :size="28"><Document /></el-icon>
        <h1 class="app-title">{{ appTitle }}</h1>
      </div>
      <div class="header-right">
        <nav class="nav-menu">
          <router-link to="/monitor" class="nav-item">监控大屏</router-link>
          <router-link to="/history" class="nav-item active">历史查询</router-link>
        </nav>
      </div>
    </header>

    <!-- 主内容区 -->
    <main class="history-main">
      <!-- 查询表单 -->
      <div class="query-section">
        <el-card shadow="never" class="query-card">
          <el-form :model="queryForm" inline class="query-form">
            <el-form-item label="摄像头">
              <el-select
                v-model="queryForm.cameraId"
                placeholder="全部"
                clearable
                style="width: 160px"
              >
                <el-option label="全部" :value="null" />
                <el-option
                  v-for="camera in cameraList"
                  :key="camera.id"
                  :label="camera.name"
                  :value="camera.id"
                />
              </el-select>
            </el-form-item>

            <el-form-item label="事件类型">
              <el-select
                v-model="queryForm.anomalyType"
                placeholder="全部"
                clearable
                style="width: 140px"
              >
                <el-option label="全部" :value="null" />
                <el-option label="摔倒" value="摔倒" />
                <el-option label="人群聚集" value="人群聚集" />
                <el-option label="打架" value="打架" />
                <el-option label="入侵" value="入侵" />
              </el-select>
            </el-form-item>

            <el-form-item label="时间范围">
              <el-date-picker
                v-model="queryForm.dateRange"
                type="daterange"
                range-separator="至"
                start-placeholder="开始日期"
                end-placeholder="结束日期"
                value-format="YYYY-MM-DD"
                style="width: 280px"
                :shortcuts="dateShortcuts"
              />
            </el-form-item>

            <el-form-item label="置信度">
              <el-slider
                v-model="queryForm.minConfidence"
                :min="0"
                :max="100"
                :step="5"
                :marks="{ 0: '0%', 50: '50%', 100: '100%' }"
                style="width: 200px"
              />
            </el-form-item>

            <el-form-item>
              <el-button type="primary" :icon="Search" @click="handleQuery">
                查询
              </el-button>
              <el-button :icon="Refresh" @click="handleReset">
                重置
              </el-button>
              <el-button :icon="Download" @click="handleExport">
                导出
              </el-button>
            </el-form-item>
          </el-form>
        </el-card>

        <!-- 统计信息 -->
        <div class="stats-row">
          <el-card shadow="never" class="stat-card">
            <div class="stat-content">
              <el-icon class="stat-icon" color="#409eff"><DataLine /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ totalCount }}</div>
                <div class="stat-label">总记录数</div>
              </div>
            </div>
          </el-card>
          <el-card shadow="never" class="stat-card">
            <div class="stat-content">
              <el-icon class="stat-icon" color="#f56c6c"><Warning /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ stats.fallCount || 0 }}</div>
                <div class="stat-label">摔倒事件</div>
              </div>
            </div>
          </el-card>
          <el-card shadow="never" class="stat-card">
            <div class="stat-content">
              <el-icon class="stat-icon" color="#e6a23c"><User /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ stats.gatherCount || 0 }}</div>
                <div class="stat-label">聚集事件</div>
              </div>
            </div>
          </el-card>
          <el-card shadow="never" class="stat-card">
            <div class="stat-content">
              <el-icon class="stat-icon" color="#67c23a"><TrendCharts /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ stats.avgConfidence ? formatConfidence(stats.avgConfidence) : '-' }}</div>
                <div class="stat-label">平均置信度</div>
              </div>
            </div>
          </el-card>
        </div>
      </div>

      <!-- 事件列表 -->
      <div class="events-section">
        <EventList
          :events="eventList"
          :loading="loading"
          :pagination="pagination"
          @view-detail="handleViewDetail"
          @page-change="handlePageChange"
          @size-change="handleSizeChange"
          @sort-change="handleSortChange"
        />
      </div>
    </main>

    <!-- 事件详情弹窗 -->
    <el-dialog
      v-model="detailVisible"
      title="事件详情"
      width="700px"
      class="event-detail-dialog"
    >
      <div v-if="currentEvent" class="event-detail">
        <!-- 截图展示 -->
        <div v-if="currentEvent.screenshot_path" class="detail-screenshot">
          <el-image
            :src="screenshotUrl"
            fit="contain"
            class="screenshot-img"
            :preview-src-list="[screenshotUrl]"
            preview-teleported
          >
            <template #error>
              <div class="image-error">
                <el-icon><Picture /></el-icon>
                <span>截图加载失败</span>
              </div>
            </template>
          </el-image>
        </div>

        <!-- 详细信息 -->
        <el-descriptions :column="2" border class="detail-info">
          <el-descriptions-item label="事件ID">{{ currentEvent.id }}</el-descriptions-item>
          <el-descriptions-item label="事件类型">
            <el-tag :type="getAnomalyTypeTagType(currentEvent.anomaly_type)" size="large">
              {{ currentEvent.anomaly_type }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="摄像头">
            {{ currentEvent.camera_id }} - {{ currentEvent.location || '未知位置' }}
          </el-descriptions-item>
          <el-descriptions-item label="发生时间">
            {{ formatDateTime(currentEvent.created_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="置信度" :span="2">
            <div class="confidence-detail">
              <el-progress
                :percentage="getConfidencePercent(currentEvent.confidence)"
                :color="getConfidenceColor(currentEvent.confidence)"
                :stroke-width="10"
              />
              <span class="confidence-text">{{ formatConfidence(currentEvent.confidence) }}</span>
            </div>
          </el-descriptions-item>
          <el-descriptions-item v-if="currentEvent.bbox_count" label="检测框数量">
            {{ currentEvent.bbox_count }}
          </el-descriptions-item>
          <el-descriptions-item v-if="currentEvent.bboxes" label="检测坐标">
            {{ formatBboxes(currentEvent.bboxes) }}
          </el-descriptions-item>
        </el-descriptions>

        <!-- 操作按钮 -->
        <div class="detail-actions">
          <el-button type="primary" :icon="Download" @click="handleDownloadScreenshot">
            下载截图
          </el-button>
          <el-button :icon="Share" @click="handleShare">
            分享
          </el-button>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Document, Search, Refresh, Download, DataLine, User, TrendCharts, Picture, Share
} from '@element-plus/icons-vue'
import EventList from '@/components/EventList.vue'
import { getEvents, getEvent } from '@/api/event'
import {
  formatDateTime,
  formatConfidence,
  getAnomalyTypeTagType,
  getScreenshotUrl,
  formatDateRange
} from '@/utils/format'

const appTitle = import.meta.env.VITE_APP_TITLE || 'YOLO监控系统'

// 摄像头列表
const cameraList = [
  { id: 1, name: '教学楼一楼' },
  { id: 2, name: '食堂' },
  { id: 3, name: '操场' },
  { id: 4, name: '宿舍区' }
]

// 查询表单
const queryForm = ref({
  cameraId: null,
  anomalyType: null,
  dateRange: null,
  minConfidence: 0
})

// 日期快捷选项
const dateShortcuts = [
  {
    text: '今天',
    value: () => {
      const today = new Date()
      const dateStr = today.toISOString().split('T')[0]
      return [dateStr, dateStr]
    }
  },
  {
    text: '最近7天',
    value: () => {
      const end = new Date()
      const start = new Date()
      start.setDate(start.getDate() - 6)
      const formatDate = (d) => d.toISOString().split('T')[0]
      return [formatDate(start), formatDate(end)]
    }
  },
  {
    text: '最近30天',
    value: () => {
      const end = new Date()
      const start = new Date()
      start.setDate(start.getDate() - 29)
      const formatDate = (d) => d.toISOString().split('T')[0]
      return [formatDate(start), formatDate(end)]
    }
  }
]

// 事件列表
const eventList = ref([])
const loading = ref(false)
const pagination = ref({
  page: 1,
  pageSize: 20,
  total: 0
})

// 统计信息
const totalCount = ref(0)
const stats = ref({
  fallCount: 0,
  gatherCount: 0,
  avgConfidence: 0
})

// 详情弹窗
const detailVisible = ref(false)
const currentEvent = ref(null)

// 计算属性
const screenshotUrl = computed(() => {
  if (!currentEvent.value?.screenshot_path) return ''
  return getScreenshotUrl(currentEvent.value.screenshot_path)
})

// 获取置信度百分比
const getConfidencePercent = (confidence) => {
  if (typeof confidence !== 'number') return 0
  return Math.round(confidence * 100)
}

// 获取置信度颜色
const getConfidenceColor = (confidence) => {
  if (confidence >= 0.8) return '#67c23a'
  if (confidence >= 0.6) return '#e6a23c'
  return '#f56c6c'
}

// 格式化检测框坐标
const formatBboxes = (bboxes) => {
  if (!bboxes) return '-'
  if (typeof bboxes === 'string') {
    return bboxes.length > 50 ? bboxes.substring(0, 50) + '...' : bboxes
  }
  return JSON.stringify(bboxes)
}

// 查询事件
const handleQuery = async () => {
  loading.value = true
  try {
    const { start_time, end_time } = formatDateRange(queryForm.value.dateRange)

    const params = {
      camera_id: queryForm.value.cameraId,
      anomaly_type: queryForm.value.anomalyType,
      start_time,
      end_time,
      limit: queryForm.value.minConfidence ? undefined : pagination.value.pageSize,
      offset: (pagination.value.page - 1) * pagination.value.pageSize
    }

    const response = await getEvents(params)
    const data = response || []

    // 客户端过滤置信度
    let filteredData = data
    if (queryForm.value.minConfidence > 0) {
      const minConf = queryForm.value.minConfidence / 100
      filteredData = data.filter(item => (item.confidence || 0) >= minConf)
    }

    eventList.value = filteredData
    totalCount.value = filteredData.length

    // 计算统计信息
    calculateStats(filteredData)
  } catch (error) {
    console.error('查询失败:', error)
    ElMessage.error('查询失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

// 重置查询
const handleReset = () => {
  queryForm.value = {
    cameraId: null,
    anomalyType: null,
    dateRange: null,
    minConfidence: 0
  }
  pagination.value.page = 1
  handleQuery()
}

// 导出
const handleExport = () => {
  ElMessage.info('导出功能开发中...')
}

// 计算统计信息
const calculateStats = (events) => {
  const fallCount = events.filter(e => e.anomaly_type === '摔倒').length
  const gatherCount = events.filter(e => e.anomaly_type === '人群聚集').length

  let totalConfidence = 0
  let confidenceCount = 0
  events.forEach(e => {
    if (typeof e.confidence === 'number') {
      totalConfidence += e.confidence
      confidenceCount++
    }
  })

  stats.value = {
    fallCount,
    gatherCount,
    avgConfidence: confidenceCount > 0 ? totalConfidence / confidenceCount : 0
  }
}

// 查看详情
const handleViewDetail = async (eventId) => {
  try {
    const response = await getEvent(eventId)
    currentEvent.value = response
    detailVisible.value = true
  } catch (error) {
    console.error('获取详情失败:', error)
    ElMessage.error('获取详情失败')
  }
}

// 页码变化
const handlePageChange = (page) => {
  pagination.value.page = page
  handleQuery()
}

// 每页数量变化
const handleSizeChange = (size) => {
  pagination.value.pageSize = size
  pagination.value.page = 1
  handleQuery()
}

// 排序变化
const handleSortChange = ({ prop, order }) => {
  if (prop === 'created_at' && order) {
    eventList.value.sort((a, b) => {
      const timeA = new Date(a.created_at).getTime()
      const timeB = new Date(b.created_at).getTime()
      return order === 'ascending' ? timeA - timeB : timeB - timeA
    })
  } else if (prop === 'confidence' && order) {
    eventList.value.sort((a, b) => {
      const confA = a.confidence || 0
      const confB = b.confidence || 0
      return order === 'ascending' ? confA - confB : confB - confA
    })
  }
}

// 下载截图
const handleDownloadScreenshot = () => {
  if (!currentEvent.value?.screenshot_path) {
    ElMessage.warning('暂无截图')
    return
  }

  const link = document.createElement('a')
  link.href = screenshotUrl.value
  link.download = `event_${currentEvent.value.id}.jpg`
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
}

// 分享
const handleShare = () => {
  ElMessage.info('分享功能开发中...')
}

// 页面加载
onMounted(() => {
  handleQuery()
})
</script>

<style lang="scss" scoped>
.history-page {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: #f5f7fa;
}

.history-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 24px;
  height: 64px;
  background: #fff;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.logo-icon {
  color: var(--primary-color);
}

.app-title {
  font-size: 20px;
  font-weight: 600;
  color: var(--text-primary);
}

.header-right {
  display: flex;
  align-items: center;
}

.nav-menu {
  display: flex;
  gap: 8px;
}

.nav-item {
  padding: 8px 16px;
  border-radius: 4px;
  color: var(--text-regular);
  text-decoration: none;
  transition: all 0.3s;

  &:hover {
    background: #f5f7fa;
    color: var(--primary-color);
  }

  &.active {
    background: var(--primary-color);
    color: #fff;
  }
}

.history-main {
  flex: 1;
  padding: 24px;
  display: flex;
  flex-direction: column;
  gap: 20px;
  overflow: hidden;
}

.query-section {
  display: flex;
  flex-direction: column;
  gap: 20px;
  flex-shrink: 0;
}

.query-card {
  .query-form {
    display: flex;
    flex-wrap: wrap;
    gap: 16px;
  }
}

.stats-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}

.stat-card {
  .stat-content {
    display: flex;
    align-items: center;
    gap: 16px;
  }

  .stat-icon {
    font-size: 32px;
  }

  .stat-info {
    flex: 1;

    .stat-value {
      font-size: 24px;
      font-weight: 600;
      color: var(--text-primary);
      line-height: 1.2;
    }

    .stat-label {
      font-size: 13px;
      color: var(--text-secondary);
      margin-top: 4px;
    }
  }
}

.events-section {
  flex: 1;
  background: #fff;
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.event-detail-dialog {
  .event-detail {
    .detail-screenshot {
      margin-bottom: 20px;

      .screenshot-img {
        width: 100%;
        max-height: 400px;
        border-radius: 8px;
        overflow: hidden;
        background: #f5f7fa;
      }

      .image-error {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        height: 300px;
        color: var(--text-secondary);

        .el-icon {
          font-size: 48px;
          margin-bottom: 8px;
        }
      }
    }

    .detail-info {
      margin-bottom: 20px;
    }

    .confidence-detail {
      display: flex;
      align-items: center;
      gap: 16px;

      .confidence-text {
        font-weight: 600;
        color: var(--text-primary);
      }
    }

    .detail-actions {
      display: flex;
      justify-content: flex-end;
      gap: 12px;
    }
  }
}

// 响应式布局
@media (max-width: 1200px) {
  .stats-row {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 768px) {
  .history-header {
    padding: 0 16px;
  }

  .header-right {
    .nav-menu {
      display: none;
    }
  }

  .stats-row {
    grid-template-columns: 1fr;
  }

  .query-card {
    .query-form {
      :deep(.el-form-item) {
        width: 100%;
        margin-right: 0;
      }
    }
  }
}
</style>
