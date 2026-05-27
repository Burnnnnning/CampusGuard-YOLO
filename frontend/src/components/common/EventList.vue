<template>
  <div class="event-list-container">
    <div v-loading="loading" class="event-list">
      <el-table
        :data="eventData"
        stripe
        border
        style="width: 100%"
        max-height="calc(100vh - 480px)"
        :default-sort="{ prop: 'created_at', order: 'descending' }"
        @sort-change="handleSortChange"
        :empty-text="'暂无事件记录'"
      >
        <el-table-column type="index" label="序号" width="100" align="center" :index="indexMethod" />

        <el-table-column
          prop="created_at"
          label="时间"
          width="170"
          sortable
          align="center"
        >
          <template #default="{ row }">
            <span class="event-time">{{ formatDateTime(row.created_at) }}</span>
          </template>
        </el-table-column>

        <el-table-column
          prop="camera_name"
          label="摄像头名称"
          width="200"
          align="center"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            <span class="camera-name">{{ row.camera_name || '摄像头 ' + row.camera_id }}</span>
          </template>
        </el-table-column>

        <el-table-column
          prop="anomaly_type"
          label="事件类型"
          width="120"
          align="center"
        >
          <template #default="{ row }">
            <el-tag :type="getAnomalyTypeTagType(row.anomaly_type)" size="small">
              {{ row.anomaly_type }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column
          prop="status"
          label="状态"
          width="120"
          align="center"
        >
          <template #default="{ row }">
            <el-tag 
              :type="row.status === 'pending' ? 'warning' : 'success'" 
              size="small"
              effect="plain"
            >
              {{ row.status === 'pending' ? '待处理' : '已处理' }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column
          prop="confidence"
          label="置信度"
          width="150"
          sortable
          align="center"
        >
          <template #default="{ row }">
            <div class="confidence-wrapper">
              <el-progress
                :percentage="getConfidencePercent(row.confidence)"
                :color="getConfidenceColor(row.confidence)"
                :stroke-width="6"
              />
              <span class="confidence-value">{{ formatConfidence(row.confidence) }}</span>
            </div>
          </template>
        </el-table-column>

        <el-table-column
          prop="camera_location"
          label="摄像头位置"
          min-width="180"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            {{ getCameraDisplay(row) }}
          </template>
        </el-table-column>

        <el-table-column
          label="操作"
          width="180"
          align="center"
          fixed="right"
        >
          <template #default="{ row }">
            <el-button
              link
              type="primary"
              :icon="View"
              @click="handleViewDetail(row)"
            >
              查看详情
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 空状态 -->
      <el-empty
        v-if="!loading && eventData.length === 0"
        description="暂无事件记录"
        :image-size="100"
      />
    </div>

    <!-- 分页 -->
    <div v-if="pagination.total > 0" class="pagination-container">
      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.pageSize"
        :page-sizes="[10, 20, 50, 100]"
        :total="pagination.total"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="handleSizeChange"
        @current-change="handleCurrentChange"
      />
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { View } from '@element-plus/icons-vue'
import {
  formatDateTime,
  formatConfidence,
  getAnomalyTypeTagType
} from '@/utils/format'

const props = defineProps({
  events: {
    type: Array,
    default: () => []
  },
  loading: {
    type: Boolean,
    default: false
  },
  pagination: {
    type: Object,
    default: () => ({
      page: 1,
      pageSize: 20,
      total: 0
    })
  }
})

const emit = defineEmits(['view-detail', 'page-change', 'size-change', 'sort-change'])

const eventData = computed(() => props.events || [])

// 获取置信度百分比
const getConfidencePercent = (confidence) => {
  if (typeof confidence !== 'number') return 0
  return Math.round(confidence * 100)
}

const indexMethod = (index) => {
  const { page, pageSize } = props.pagination
  return (page - 1) * pageSize + index + 1
}

const getCameraDisplay = (row) => {
  const name = row.camera_name || '摄像头 ' + row.camera_id
  const location = row.camera_location
  return location ? `${name} - ${location}` : name
}

// 获取置信度颜色
const getConfidenceColor = (confidence) => {
  if (confidence >= 0.8) return '#67c23a'
  if (confidence >= 0.6) return '#e6a23c'
  return '#f56c6c'
}

// 查看详情
const handleViewDetail = (event) => {
  emit('view-detail', event.id)
}

// 处理页码变化
const handleCurrentChange = (page) => {
  emit('page-change', page)
}

// 处理每页数量变化
const handleSizeChange = (size) => {
  emit('size-change', size)
}

// 处理排序变化
const handleSortChange = ({ prop, order }) => {
  emit('sort-change', { prop, order })
}
</script>

<style lang="scss" scoped>
.event-list-container {
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow: hidden;
}

.event-list {
  flex: 1;

  .event-time {
    font-size: 13px;
  }

  .confidence-wrapper {
    display: flex;
    flex-direction: column;
    gap: 4px;

    .confidence-value {
      font-size: 12px;
      color: var(--text-secondary);
    }
  }

  :deep(.el-table) {
    font-family: 'Microsoft YaHei', sans-serif;
    font-size: 14px;
    font-weight: bold;

    .el-table__body-wrapper {
      .el-table__row {
        &:hover {
          background-color: #f5f7fa;
        }
      }
    }

    .el-tag {
      font-size: 14px;
    }
  }
}

.pagination-container {
  padding: 16px 0;
  display: flex;
  justify-content: center;
  background: #fff;
  border-top: 1px solid var(--border-light);
}

:deep(.el-empty) {
  padding: 60px 0;
}
</style>
