# MP4 视频文件检测功能说明

## 功能概述

在原有的监控大屏页面中添加了视频文件检测功能，可以像使用 RTSP 视频流一样使用本地 MP4 视频文件进行异常行为检测。

## 修改内容

### 后端修改

| 文件 | 修改说明 |
|------|---------|
| `backend/app/config.py` | 更新模型类别：`fall down` (摔倒-异常), `stand person` (站立-正常) |
| `backend/app/services/detector_service.py` | 重写检测器，使用 ultralytics YOLO |
| `backend/app/services/stream_service.py` | 增强 `StreamProcessor` 支持视频文件检测 |
| `backend/app/routes/stream.py` | 简化路由，统一支持 RTSP 和视频文件 |
| `backend/run.py` | 更新 API 端点列表 |

### 前端修改

| 文件 | 修改说明 |
|------|---------|
| `frontend/src/api/stream.js` | 更新 API 调用，支持视频文件 |
| `frontend/src/views/Monitor.vue` | 添加摄像头时可以选择 RTSP 或本地视频文件 |
| `frontend/src/components/monitor/VideoStream.vue` | 支持 RTSP 和视频文件两种模式 |

### 删除文件

- `backend/app/services/video_file_service.py` (独立视频文件服务)
- `backend/test_video_detection.py` (测试脚本)

## 使用方法

### 前端操作

1. 打开浏览器访问 `http://localhost:5173`
2. 点击监控大屏中的 **"添加摄像头"** 按钮
3. 在对话框中选择输入类型：
   - **RTSP视频流**：输入 RTSP 地址
   - **本地视频文件**：从下拉列表选择视频文件
4. 填写摄像头ID和位置描述
5. 点击"确定"

### 启动检测

添加摄像头后，点击视频卡片上的 **"启动"** 按钮即可开始检测。

- RTSP 模式：实时监控视频流，显示 FPS
- 视频文件模式：播放本地视频文件，进行帧检测，不显示 FPS

### 检测结果

- **摔倒 (fall down)**: 红色边界框 + [异常] 标签 + 触发告警
- **站立人员 (stand person)**: 绿色边界框 + 不触发告警

## API 端点

### 视频检测

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/stream/start` | 启动检测 (支持 RTSP 和视频文件) |
| POST | `/stream/<id>/stop` | 停止检测 |
| GET | `/stream/<id>/feed` | 获取 MJPEG 视频流 |
| GET | `/stream/<id>/status` | 获取检测状态 |
| GET | `/stream/status` | 获取所有检测状态 |
| GET | `/stream/videos/list` | 列出可用视频文件 |
| GET | `/stream/videos/<id>/anomalies` | 获取视频文件检测到的异常 |
| GET | `/stream/model/classes` | 获取模型类别信息 |

## 请求示例

### 启动 RTSP 视频流

```bash
curl -X POST http://localhost:5000/stream/start \
  -H "Content-Type: application/json" \
  -d '{
    "camera_id": 1,
    "source": "rtsp://...",
    "location": "教学楼",
    "is_video_file": false
  }'
```

### 启动视频文件检测

```bash
curl -X POST http://localhost:5000/stream/start \
  -H "Content-Type: application/json" \
  -d '{
    "camera_id": 1,
    "source": "D:/Desktop/ClaudeCode/摔倒参考.mp4",
    "location": "测试视频",
    "is_video_file": true
  }'
```

## 注意事项

1. 视频文件应放在项目根目录：`D:/Desktop/ClaudeCode/`
2. 支持的视频格式：MP4, AVI, MOV, MKV, FLV, WMV
3. 模型文件 `best.pt` 应存在于 `backend/models/` 目录
4. 确保已安装 ultralytics 库：`pip install ultralytics`

## 快速测试

```bash
# 1. 启动后端
cd backend
python run.py

# 2. 启动前端
cd frontend
npm install
npm run dev

# 3. 浏览器访问
# http://localhost:5173

# 4. 点击"添加摄像头"，选择"本地视频文件"
# 5. 选择"摔倒参考.mp4"
# 6. 点击"确定"
# 7. 点击视频卡片上的"启动"按钮
```

## 技术实现

### 后端

- 统一使用 `cv2.VideoCapture(source)` 打开 RTSP 或视频文件
- `StreamProcessor` 根据 `is_video_file` 参数区分处理模式
- 视频文件模式：追踪帧进度、记录检测到的异常

### 前端

- 添加摄像头对话框提供两种输入方式选择
- `VideoStream` 组件根据 `isVideoFile` prop 区分显示逻辑
- 使用统一的 `/stream/start` API 端点
