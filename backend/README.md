# YOLO校园监控异常行为检测系统

基于改进YOLO的高校校园监控异常行为检测系统后端服务。

## 核心功能

1. **视频流接入** - 接收RTSP视频流并进行实时展示
2. **异常行为检测** - 实时识别"摔倒"和"人群聚集"两种异常行为
3. **智能报警** - 检测到异常时自动触发报警，记录事件
4. **事件归档** - 自动保存异常事件截图和结构化日志
5. **历史查询** - 支持按摄像头、类型、时间范围查询历史事件

## 项目结构

```
yolo_detection_system/
├── app/
│   ├── __init__.py          # Flask应用初始化
│   ├── config.py            # 系统配置
│   ├── core/                # 核心模块
│   │   ├── detector.py      # YOLO检测器
│   │   └── stream.py       # 视频流处理器
│   ├── database/            # 数据库模块
│   │   └── db.py          # 数据库操作
│   └── api/                # API接口
│       └── __init__.py    # RESTful API
├── models/                 # 模型文件目录（放置best.pt）
├── logs/                   # 日志目录
├── screenshots/             # 截图保存目录
├── run.py                  # 启动文件
├── requirements.txt        # Python依赖
└── README.md
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 放置模型文件

将训练好的 `best.pt` 模型文件放置到 `models/` 目录下。

### 3. 启动服务

```bash
python run.py
```

服务将在 `http://localhost:5000` 启动。

## API接口

### 视频流接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/stream/start` | 启动视频流检测 |
| POST | `/api/stream/<camera_id>/stop` | 停止视频流 |
| GET | `/api/stream/<camera_id>/feed` | 获取MJPEG视频流 |
| GET | `/api/stream/status` | 获取所有流状态 |

### 事件查询接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/events` | 查询异常事件 |
| GET | `/api/events/<event_id>` | 获取事件详情 |

### 系统接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/info` | 获取系统信息 |
| GET | `/api/health` | 健康检查 |

## 使用示例

### 启动视频流检测

```bash
curl -X POST http://localhost:5000/api/stream/start \
  -H "Content-Type: application/json" \
  -d '{
    "camera_id": 1,
    "rtsp_url": "rtsp://username:password@192.168.1.100:554/stream1",
    "location": "教学楼"
  }'
```

### 获取MJPEG视频流

在HTML中使用 `<img>` 标签直接播放：

```html
<img src="http://localhost:5000/api/stream/1/feed">
```

### 查询历史事件

```bash
curl "http://localhost:5000/api/events?camera_id=1&limit=10"
```

## Vue 3前端调用示例

```javascript
import axios from 'axios'

const api = axios.create({
  baseURL: 'http://localhost:5000/api',
  timeout: 60000
})

// 启动视频流
await api.post('/stream/start', {
  camera_id: 1,
  rtsp_url: 'rtsp://...',
  location: '教学楼'
})

// 获取视频流地址（用于video标签）
const streamUrl = `http://localhost:5000/api/stream/1/feed`

// 查询历史事件
const events = await api.get('/events', {
  params: { camera_id: 1, limit: 10 }
})
```

## 异常行为类型

系统支持检测的异常行为：
- `fall` - 摔倒
- `crowd` - 人群聚集

## 注意事项

1. 确保 `best.pt` 模型文件与代码兼容
2. RTSP流地址需要正确配置网络访问权限
3. 视频流检测会占用CPU/GPU资源
4. 建议使用GPU加速以提高检测性能
