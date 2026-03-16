# YOLO校园监控异常行为检测系统

基于YOLO的校园监控异常行为检测系统后端服务。

## 核心功能

1. **视频流接入** - 接收RTSP视频流并进行实时展示
2. **异常行为检测** - 实时识别"摔倒"、"站立人员"等行为
3. **智能报警** - 检测到异常时自动触发报警，记录事件
4. **历史查询** - 支持按摄像头、时间范围查询历史事件

## 项目结构

```
backend/
├── app/
│   ├── __init__.py           # Flask应用
│   ├── config.py             # 配置管理
│   ├── models.py             # SQLAlchemy ORM 模型
│   ├── routes/               # 路由层
│   │   ├── stream.py        # 视频流路由
│   │   └── ...
│   ├── services/             # 业务逻辑层
│   │   ├── detector_service.py  # YOLO检测服务
│   │   └── ...
│   └── utils/                # 工具类
├── models/                   # YOLO模型文件目录
├── init_database.sql         # 数据库初始化脚本
├── requirements.txt          # Python依赖
└── run.py                   # 启动文件
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 数据库配置

```bash
# 创建数据库
mysql -u root -p -e "CREATE DATABASE yolo_detection CHARACTER SET utf8mb4;"

# 导入初始化脚本
mysql -u root -p yolo_detection < init_database.sql
```

### 3. 放置模型文件

将训练好的 `best.pt` 模型文件放置到 `models/` 目录下。

### 4. 启动服务

```bash
python run.py
```

服务将在 `http://localhost:5000` 启动。

## API接口

### 视频流接口

| 方法   | 路径                         | 说明         |
| ---- | -------------------------- | ---------- |
| POST | `/stream/start`            | 启动视频流检测    |
| POST | `/stream/<camera_id>/stop` | 停止视频流      |
| GET  | `/stream/<camera_id>/feed` | 获取MJPEG视频流 |
| GET  | `/stream/status`           | 获取所有流状态    |

## 使用示例

### 启动视频流检测

```bash
curl -X POST http://localhost:5000/stream/start \
  -H "Content-Type: application/json" \
  -d '{
    "camera_id": 1,
    "source": "rtsp://username:password@192.168.1.100:554/stream1",
    "location": "教学楼"
  }'
```

## 异常行为类型

系统支持检测的行为类型：

- `fall down` - 摔倒（异常）
- `stand person` - 站立人员（正常）

## 数据库表结构

### cameras 表

| 字段         | 类型           | 说明        |
| ---------- | ------------ | --------- |
| id         | INT          | 自增主键      |
| camera_id | INT          | 摄像头ID（唯一） |
| rtsp_url  | VARCHAR(512) | RTSP视频流地址 |
| location   | VARCHAR(255) | 摄像头位置     |
| status     | VARCHAR(20)  | 状态        |

### events 表

| 字段               | 类型           | 说明    |
| ---------------- | ------------ | ----- |
| id               | INT          | 自增主键  |
| camera_id        | INT          | 摄像头ID |
| anomaly_type     | VARCHAR(50)  | 异常类型  |
| confidence       | FLOAT        | 置信度   |
| screenshot_path  | VARCHAR(512) | 截图路径  |
| created_at       | DATETIME     | 创建时间  |
