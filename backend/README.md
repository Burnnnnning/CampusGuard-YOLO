# YOLO校园监控异常行为检测系统

基于 YOLO 的校园监控异常行为检测系统后端服务 v4.0，支持多摄像头模式、RTSP 视频流和本地视频文件检测。

## 核心功能

- **视频流接入** — 支持 RTSP 视频流和本地视频文件
- **异常行为检测** — 实时识别摔倒、站立人员等行为
- **人群聚集检测** — 基于 DBSCAN 聚类算法，带时间平滑和冷却机制
- **摔倒延迟告警** — 持续检测确认后才触发告警，降低误报
- **智能报警** — 检测到异常时自动记录事件并保存截图
- **历史查询** — 支持按摄像头、时间范围、事件类型多维度查询
- **多摄像头管理** — 创建、配置、启停多个摄像头

## 项目结构

```
backend/
├── run.py                         # 启动入口
├── requirements.txt               # Python 依赖
├── init_database.sql              # 数据库初始化 SQL
├── models/
│   └── best.pt                    # YOLO 模型权重文件
├── videos/                        # 本地视频文件
├── screenshots/events/            # 事件截图（运行时生成）
├── app/
│   ├── __init__.py                # Flask 应用初始化
│   ├── config.py                  # 全局配置
│   ├── models.py                  # ORM 数据模型 (Camera, Event)
│   ├── routes/
│   │   ├── __init__.py            # 蓝图注册
│   │   ├── stream.py              # 视频流相关路由
│   │   ├── events.py              # 事件管理路由
│   │   ├── system.py              # 系统信息路由
│   │   └── camera.py              # 摄像头管理路由
│   ├── services/
│   │   ├── __init__.py            # 服务导出
│   │   ├── detector_service.py    # YOLO 检测服务（单例）
│   │   ├── stream_service.py      # 多摄像头视频流管理
│   │   ├── event_service.py       # 异常事件业务逻辑
│   │   ├── crowd_service.py       # 人群聚集检测（DBSCAN）
│   │   └── fall_down_service.py   # 摔倒延迟告警
│   └── utils/
│       ├── __init__.py            # 工具导出
│       ├── response_util.py       # 统一响应格式
│       └── my_custom_json_encoder.py  # JSON 序列化扩展
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置数据库

```bash
mysql -u root -p -e "CREATE DATABASE yolo_detection CHARACTER SET utf8mb4;"
mysql -u root -p yolo_detection < init_database.sql
```

数据库连接配置在 [config.py](app/config.py) 中，可通过环境变量覆盖：

| 环境变量 | 默认值 | 说明 |
|----------|--------|------|
| MYSQL_USER | root | 数据库用户 |
| MYSQL_PASSWORD | 200401 | 数据库密码 |
| MYSQL_HOST | localhost | 数据库地址 |
| MYSQL_PORT | 3306 | 数据库端口 |
| MYSQL_DATABASE | yolo_detection | 数据库名 |

### 3. 放置模型文件

将训练好的 YOLO 模型文件命名为 `best.pt` 放入 `models/` 目录。

### 4. 启动服务

```bash
python run.py
```

服务将在 `http://0.0.0.0:5000` 启动。

## API 接口

### 系统接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/system/info` | 系统基本信息 |
| GET | `/api/system/status` | 系统运行状态（CPU/内存/磁盘） |
| GET | `/api/system/config` | 系统配置信息（脱敏） |
| GET | `/api/system/health` | 健康检查 |
| GET | `/api/system/databases/status` | 数据库状态 |
| GET | `/api/system/statistics` | 系统综合统计 |

### 视频流接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/stream/start` | 启动视频流检测 |
| POST | `/api/stream/stop` | 停止视频流 |
| GET | `/api/stream/status` | 获取视频流状态 |
| GET | `/api/stream/feed` | 获取 MJPEG 视频流 |
| GET | `/api/stream/frame` | 获取最新帧（带检测框） |
| GET | `/api/stream/detections` | 获取最新检测结果 |
| GET | `/api/streams/videos/list` | 列出可用视频文件 |
| GET | `/api/detect/classes` | 获取检测类别信息 |
| PUT | `/api/detect/threshold` | 设置置信度阈值 |

### 摄像头管理接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/cameras` | 获取摄像头列表 |
| POST | `/api/cameras` | 创建摄像头 |
| GET | `/api/cameras/<id>` | 获取摄像头详情 |
| PUT | `/api/cameras/<id>` | 更新摄像头配置 |
| DELETE | `/api/cameras/<id>` | 删除摄像头及其事件 |

### 事件接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/events` | 多维度查询事件（分页） |
| GET | `/api/events/recent` | 最近事件 |
| GET | `/api/events/<id>` | 事件详情 |
| GET | `/api/events/<id>/screenshot` | 事件截图 |
| DELETE | `/api/events/<id>` | 删除事件 |
| PUT | `/api/events/<id>/status` | 更新事件状态 |
| GET | `/api/events/statistics` | 事件统计 |
| GET | `/api/events/types` | 事件类型列表 |
| GET | `/api/alerts/today` | 今日告警 |
| GET | `/api/alerts/summary` | 告警摘要 |

## 异常行为类型

| 英文名称 | 中文名称 | 类型 |
|----------|----------|------|
| fall down | 摔倒 | 异常 |
| stand person | 站立人员 | 正常 |
| crowd_gathering | 人群聚集 | 异常（系统检测生成） |

## 检测算法说明

### 摔倒延迟告警

摔倒检测启用延迟确认机制：只有当摔倒状态持续超过 `FALL_DOWN_DELAY_THRESHOLD`（默认 3 秒）后才触发告警，配合 IoU 位置匹配和冷却时间，有效降低误报。

### 人群聚集检测

基于 DBSCAN 聚类算法对人员脚部位置进行空间聚类，结合时间段平滑和冷却机制，防止短暂聚集引起的误报。当同一区域聚集人数超过 `CROWD_MIN_SAMPLES`（默认 5 人）且持续一定时间后触发告警。

## 数据库表结构

### camera 表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 自增主键 |
| name | VARCHAR(100) | 摄像头名称 |
| url | VARCHAR(512) | 视频源地址 |
| location | VARCHAR(255) | 位置描述 |
| status | VARCHAR(20) | 状态：running / stopped |
| source_type | VARCHAR(20) | 视频源类型：rtsp / file |

### events 表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 自增主键 |
| camera_id | INT | 关联摄像头ID |
| anomaly_type | VARCHAR(50) | 异常类型 |
| confidence | FLOAT | 置信度 |
| screenshot_path | VARCHAR(512) | 截图路径 |
| status | VARCHAR(20) | 状态：pending / processed |
| created_at | DATETIME | 创建时间 |

## 技术栈

- **框架**: Flask 3.0
- **ORM**: Flask-SQLAlchemy
- **数据库**: MySQL (pymysql)
- **目标检测**: YOLO (ultralytics 8.1)
- **聚类算法**: DBSCAN (scikit-learn)
- **图像处理**: OpenCV, Pillow
- **生产部署**: Gunicorn + Eventlet
