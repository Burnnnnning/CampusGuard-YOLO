# 后端配置修复说明

## 问题诊断

原始错误：
```
ImportError: cannot import name 'ANOMALY_CLASSES' from 'app.config'
```

## 修复内容

### 1. config.py 修复

**问题**：
- `ANOMALY_CLASSES` 和 `MODEL_CLASSES` 定义为类变量而不是 `Config` 类的属性
- `DevelopmentConfig` 中引用 `SQLITE_DATABASE_PATH` 而非 `Config.SQLITE_DATABASE_PATH`

**修复**：
- 所有配置变量都定义在 `Config` 类内部
- `DevelopmentConfig` 使用 `Config.SQLITE_DATABASE_PATH` 引用

### 2. detector_service.py 修复

**问题**：
- 直接导入 `ANOMALY_CLASSES` 和 `MODEL_CLASSES` 而非通过 `Config` 类

**修复**：
```python
from app.config import Config  # 只导入 Config 类

# 在代码中使用：
is_anomaly = class_name in Config.ANOMALY_CLASSES
label_cn = Config.MODEL_CLASSES.get(class_name, class_name)
```

### 3. core/detector.py 修复

**问题**：
- 直接导入 `MODEL_PATH`, `CONFIDENCE_THRESHOLD`, `ANOMALY_CLASSES` 而非通过 `Config` 类

**修复**：
- 只导入 `Config` 类
- 所有变量引用改为 `Config.MODEL_PATH`, `Config.CONFIDENCE_THRESHOLD`, `Config.ANOMALY_CLASSES`

### 4. 模型加载兼容性

**问题**：
```
WeightsUnpickler error: Unsupported global: GLOBAL ultralytics.nn.tasks.DetectionModel
```

**解决方案**：
- 在 `_load_model` 方法中添加 `torch.serialization.add_safe_globals()`

## 验证结果

运行 `python backend/run.py` 已验证成功启动，所有路由正确注册：

## 已注册的 API 端点

| 端点 | 方法 | 说明 |
|-------|------|------|
| `/stream/start` | POST | 启动检测（支持 RTSP 和视频文件）|
| `/stream/<id>/stop` | POST | 停止检测 |
| `/stream/<id>/feed` | GET | 获取视频流画面 |
| `/stream/<id>/status` | GET | 视频流状态 |
| `/stream/status` | GET | 所有流状态 |
| `/stream/videos/list` | GET | 列出可用视频文件 |
| `/stream/videos/<id>/anomalies` | GET | 获取视频检测结果 |
| `/stream/model/classes` | GET | 模型类别信息 |
| `/events/*` | 多种 | 事件管理 |
| `/system/*` | 多种 | 系统信息 |

## 模型类别配置

| 英文类别 | 中文标签 | 类型 | 显示 |
|---------|---------|------|------|
| fall down | 摔倒 | 异常 | 红色框 + [异常] 标签 |
| stand person | 站立人员 | 正常 | 绿色框 |

## 使用方法

### 后端启动
```bash
cd backend
python run.py
```

### 前端使用
1. 启动前端：`cd frontend && npm run dev`
2. 访问：`http://localhost:5173`
3. 点击"添加摄像头"
4. 选择"本地视频文件"输入类型
5. 从下拉列表选择"摔倒参考.mp4"
6. 点击"确定"
7. 点击视频卡片上的"启动"按钮

### API 测试
```bash
# 列出可用视频
curl http://localhost:5000/stream/videos/list

# 启动视频检测
curl -X POST http://localhost:5000/stream/start \
  -H "Content-Type: application/json" \
  -d '{
    "camera_id": 1,
    "source": "D:/Desktop/ClaudeCode/摔倒参考.mp4",
    "location": "测试视频",
    "is_video_file": true
  }'

# 停止检测
curl -X POST http://localhost:5000/stream/1/stop

# 获取模型类别
curl http://localhost:5000/stream/model/classes
```

## 注意事项

1. 如果仍有模型加载问题，后端仍可正常启动（API 端点可用），只是检测功能会返回空结果
2. 数据库首次启动会自动创建在 `backend/detection.db`
3. 视频文件应在项目根目录 `D:/Desktop/ClaudeCode/`
4. 支持的视频格式：MP4, AVI, MOV, MKV, FLV, WMV
