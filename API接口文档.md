# 前后端 API 接口文档

> 本文档记录了 YOLO 校园监控异常行为检测系统前后端 API 接口的完整对应关系

## 目录

- [基础配置](#基础配置)
- [事件管理模块](#一事件管理模块)
- [视频流管理模块](#二视频流管理模块)
- [系统管理模块](#三系统管理模块)
- [接口调用示例](#四接口调用示例)

---

## 基础配置

### 环境地址

| 环境 | 前端请求地址 | 后端监听地址 |
|------|-------------|-------------|
| 开发环境 | `http://localhost:5000/api` | `http://0.0.0.0:5000` |
| 生产环境 | `/api` (相对路径) | `http://0.0.0.0:5000` |

### 配置文件

| 文件路径 | 说明 |
|---------|------|
| `frontend/.env.development` | 前端开发环境配置 |
| `frontend/.env.production` | 前端生产环境配置 |
| `frontend/src/utils/http.js` | HTTP 客户端配置 |
| `backend/run.py` | 后端服务启动配置 |

---

## 一、事件管理模块

### 前端文件

`frontend/src/api/event.js`

### 后端文件

`backend/app/routes/events.py`

### 接口列表

| 前端函数 | 前端调用地址 | 后端路由地址 | 请求方式 | 功能描述 |
|---------|-------------|-------------|---------|---------|
| `getEvents(params)` | `/events` | `/api/events` | GET | 查询异常事件列表 |
| `getEvent(eventId)` | `/events/{id}` | `/api/events/{id}` | GET | 获取事件详情 |
| `getLatestEvents(limit)` | `/events` | `/api/events` | GET | 获取最新事件 |
| `getEventsByTimeRange(...)` | `/events` | `/api/events` | GET | 按时间范围查询 |
| `getTodayAlerts()` | `/events` | `/api/events` | GET | 今日告警统计 |

### 接口详情

#### 1. 查询异常事件列表

```
GET /api/events
```

**Query Parameters:**

| 参数名 | 类型 | 必填 | 说明 |
|-------|------|------|------|
| camera_id | int | 否 | 摄像头ID |
| anomaly_type | string | 否 | 异常类型 |
| start_time | string | 否 | 开始时间（ISO格式） |
| end_time | string | 否 | 结束时间（ISO格式） |
| page | int | 否 | 页码（默认1） |
| page_size | int | 否 | 每页数量（默认20） |

#### 2. 获取事件详情

```
GET /api/events/{event_id}
```

**Path Parameters:**

| 参数名 | 类型 | 必填 | 说明 |
|-------|------|------|------|
| event_id | int | 是 | 事件ID |

#### 3. 获取最新事件

```
GET /api/events?limit={limit}
```

**Query Parameters:**

| 参数名 | 类型 | 必填 | 说明 |
|-------|------|------|------|
| limit | int | 否 | 返回数量（默认5） |

### 后端预留接口

| 后端路由地址 | 请求方式 | 功能描述 |
|-------------|---------|---------|
| `/api/events/recent` | GET | 获取最近事件 |
| `/api/events/{id}/screenshot` | GET | 获取事件截图 |
| `/api/events/{id}` | DELETE | 删除事件 |
| `/api/events/statistics` | GET | 事件统计信息 |
| `/api/events/types` | GET | 获取事件类型 |
| `/api/events/locations` | GET | 获取事件位置 |
| `/api/events/export` | POST | 导出事件数据 |
| `/api/alerts/summary` | GET | 警报摘要 |
| `/api/alerts/subscribe` | POST | 订阅警报 |

---

## 二、视频流管理模块

### 前端文件

`frontend/src/api/stream.js`

### 后端文件

`backend/app/routes/stream.py`

### 接口列表

| 前端函数 | 前端调用地址 | 后端路由地址 | 请求方式 | 功能描述 |
|---------|-------------|-------------|---------|---------|
| `startStream(...)` | `/stream/start` | `/api/stream/start` | POST | 启动视频检测 |
| `stopStream(cameraId)` | `/stream/{id}/stop` | `/api/stream/{id}/stop` | POST | 停止视频流 |
| `getStreamUrl(cameraId)` | - | `/api/stream/{id}/feed` | GET | MJPEG流地址 |
| `getStreamStatus()` | `/stream/status` | `/api/stream/status` | GET | 获取流状态 |
| `checkStreamStatus(cameraId)` | `/stream/{id}/status` | `/api/stream/{id}/status` | GET | 检查单个流状态 |
| `listVideoFiles(directory)` | `/stream/videos/list` | `/api/stream/videos/list` | GET | 列出视频文件 |
| `getVideoAnomalies(cameraId)` | `/stream/videos/{id}/anomalies` | `/api/stream/videos/{id}/anomalies` | GET | 获取视频异常 |
| `getModelClasses()` | `/stream/model/classes` | `/api/stream/model/classes` | GET | 获取模型类别 |

### 接口详情

#### 1. 启动视频检测

```
POST /api/stream/start
```

**Request Body:**

| 参数名 | 类型 | 必填 | 说明 |
|-------|------|------|------|
| camera_id | int | 是 | 摄像头ID |
| source | string | 是 | RTSP地址或视频文件路径 |
| location | string | 是 | 位置描述 |
| is_video_file | boolean | 否 | 是否为视频文件（默认false） |

#### 2. 停止视频流

```
POST /api/stream/{camera_id}/stop
```

**Path Parameters:**

| 参数名 | 类型 | 必填 | 说明 |
|-------|------|------|------|
| camera_id | int | 是 | 摄像头ID |

#### 3. 获取MJPEG流地址

```
GET /api/stream/{camera_id}/feed
```

**返回:** JPEG 图像流（用于 img 标签直接显示）

#### 4. 获取所有视频流状态

```
GET /api/stream/status
```

#### 5. 列出可用视频文件

```
GET /api/stream/videos/list
```

**Query Parameters:**

| 参数名 | 类型 | 必填 | 说明 |
|-------|------|------|------|
| directory | string | 否 | 指定目录路径 |

### 后端预留接口

| 后端路由地址 | 请求方式 | 功能描述 |
|-------------|---------|---------|
| `/api/streams` | GET | 获取所有视频流列表 |
| `/api/streams/{id}` | GET | 获取摄像头详情 |
| `/api/streams/{id}/start` | POST | 启动流检测 |
| `/api/streams/{id}/stop` | POST | 停止流检测 |
| `/api/streams/{id}/status` | GET | 获取流状态 |
| `/api/streams/{id}/frame` | GET | 获取最新帧图像 |
| `/api/streams/{id}/detections` | GET | 获取检测结果 |
| `/api/cameras` | POST | 添加摄像头 |
| `/api/cameras/{id}` | PUT | 更新摄像头 |
| `/api/cameras/{id}` | DELETE | 删除摄像头 |
| `/api/detect/video` | POST | 本地视频检测 |
| `/api/detect/threshold` | PUT | 设置置信度阈值 |
| `/api/detect/classes` | GET | 获取检测类别 |

---

## 三、系统管理模块

### 前端文件

`frontend/src/api/system.js`

### 后端文件

`backend/app/routes/system.py`

### 接口列表

| 前端函数 | 前端调用地址 | 后端路由地址 | 请求方式 | 功能描述 |
|---------|-------------|-------------|---------|---------|
| `getSystemInfo()` | `/info` | `/api/info` | GET | 获取系统信息 |
| `healthCheck()` | `/health` | `/api/health` | GET | 健康检查 |
| `getSystemStats()` | `/stats` | `/api/stats` | GET | 系统统计信息 |

### 接口详情

#### 1. 获取系统信息

```
GET /api/info
```

**返回示例:**

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "app_name": "校园监控系统",
    "version": "1.0.0",
    "description": "基于 YOLO 的校园异常行为检测系统",
    "python_version": "3.x.x",
    "current_time": "2025-01-01T12:00:00"
  }
}
```

#### 2. 健康检查

```
GET /api/health
```

**返回示例:**

```json
{
  "status": "healthy",
  "timestamp": "2025-01-01T12:00:00",
  "services": {
    "database": "connected",
    "model": "loaded",
    "streams": 2
  }
}
```

#### 3. 系统统计信息

```
GET /api/stats
```

### 后端预留接口

| 后端路由地址 | 请求方式 | 功能描述 |
|-------------|---------|---------|
| `/api/system/info` | GET | 系统基本信息 |
| `/api/system/status` | GET | 系统运行状态 |
| `/api/system/config` | GET | 系统配置信息 |
| `/api/system/health` | GET | 健康检查 |
| `/api/system/databases/status` | GET | 数据库状态 |
| `/api/system/logs` | GET | 系统日志 |
| `/api/system/version` | GET | 版本信息 |
| `/api/system/statistics` | GET | 综合统计信息 |

---

## 四、接口调用示例

### JavaScript 调用示例

```javascript
// 查询事件列表
import { getEvents } from '@/api/event';

const fetchEvents = async () => {
  const result = await getEvents({
    camera_id: 1,
    anomaly_type: '摔倒',
    start_time: '2025-01-01T00:00:00Z',
    end_time: '2025-01-31T23:59:59Z'
  });
  console.log(result);
};

// 启动视频检测
import { startStream } from '@/api/stream';

const startDetection = async () => {
  const result = await startStream(
    1,
    'rtsp://admin:password@192.168.1.100:554/stream1',
    '教学楼一楼',
    false
  );
  console.log(result);
};

// 健康检查
import { healthCheck } from '@/api/system';

const checkHealth = async () => {
  const result = await healthCheck();
  console.log(result);
};
```

### 完整请求路径示例（开发环境）

| 前端调用 | 实际请求地址 |
|---------|-------------|
| `getEvents({ camera_id: 1 })` | `http://localhost:5000/api/events?camera_id=1` |
| `startStream(1, 'rtsp://...', '教学楼')` | `http://localhost:5000/api/stream/start` |
| `healthCheck()` | `http://localhost:5000/api/health` |

---

## 五、注意事项

1. **前端 baseURL 配置**: `/api` 会自动拼接到所有请求前
2. **后端路由前缀**: 后端路由装饰器中已包含完整路径 `/api/xxx`
3. **未匹配接口**: 后端有部分接口前端未调用，为预留功能
4. **跨域配置**: 后端已启用 CORS，允许跨域请求
5. **超时设置**: HTTP 请求超时时间为 60 秒

---

## 六、异常类型说明

当前系统支持的异常类型：

| 类型 | 中文 | 告警级别 |
|------|------|---------|
| fall | 摔倒 | 严重告警 |
| crowd | 人群聚集 | 重要告警 |

---

*文档更新时间: 2025年*
