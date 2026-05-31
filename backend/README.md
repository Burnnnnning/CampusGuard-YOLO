# YOLO校园监控异常行为检测系统

基于 YOLO 的校园监控异常行为检测系统后端服务，支持多摄像头模式、RTSP 视频流和本地视频文件检测。

## 核心功能

- **视频流接入** — 支持 RTSP 视频流和本地视频文件
- **异常行为检测** — 实时识别摔倒、站立人员等行为
- **人群聚集检测** — 基于 DBSCAN 聚类算法，带时间平滑和冷却机制
- **摔倒延迟告警** — 持续检测确认后才触发告警，配合 IoU 位置匹配和站立恢复检测，降低误报
- **智能报警** — 检测到异常时自动记录事件并保存截图（异步事件队列处理）
- **历史查询** — 支持按摄像头、时间范围、事件类型、置信度多维度查询
- **多摄像头管理** — 创建、配置、启停、软删除多个摄像头
- **自定义模型支持** — 内置 DySample 动态上采样模块注册，支持加载改进版 YOLO 模型

## 项目结构

```
backend/
├── run.py                         # 启动入口
├── requirements.txt               # Python 依赖
├── init_database.sql              # 数据库初始化 SQL（含种子数据）
├── models/
│   ├── best.pt                    # 基础 YOLO 模型
│   ├── best_DySample.pt           # DySample 改进版模型
│   └── best_YOLO11n.pt            # YOLO11n 模型（当前默认）
├── videos/                        # 本地视频文件
├── screenshots/events/            # 事件截图（运行时生成）
├── app/
│   ├── __init__.py                # Flask 应用初始化（工厂函数模式）
│   ├── config.py                  # 全局配置
│   ├── models.py                  # ORM 数据模型 (Camera, Event)
│   ├── routes/
│   │   ├── __init__.py            # 蓝图注册
│   │   ├── stream.py              # 视频流相关路由
│   │   ├── events.py              # 事件管理路由
│   │   ├── system.py              # 系统健康检查路由
│   │   └── camera.py              # 摄像头管理路由（CRUD + 软删除）
│   ├── services/
│   │   ├── __init__.py            # 服务导出
│   │   ├── detector_service.py    # YOLO 检测服务（单例，支持自定义模块）
│   │   ├── stream_service.py      # 多摄像头视频流管理
│   │   ├── event_service.py       # 异常事件业务逻辑
│   │   ├── crowd_service.py       # 人群聚集检测（DBSCAN + 时间平滑）
│   │   └── fall_down_service.py   # 摔倒延迟告警（IoU 匹配 + 状态跟踪）
│   ├── updownsample/
│   │   ├── __init__.py            # DySample 模块导出
│   │   └── dysample.py            # DySample 动态上采样实现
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

将训练好的 YOLO 模型文件放入 `models/` 目录。默认可用的模型：

| 文件名 | 说明 |
|--------|------|
| `best_YOLO11n.pt` | **当前默认模型**（基于 YOLO11n） |
| `best_DySample.pt` | 集成 DySample 动态上采样的改进模型 |
| `best.pt` | 基础模型 |

切换模型请修改 [config.py](app/config.py) 中的 `MODEL_PATH` 配置项。

### 4. 启动服务

```bash
python run.py
```

服务将在 `http://0.0.0.0:5000` 启动。

## API 接口

### 系统接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/system/health` | 健康检查（模型状态 + 视频流状态） |

### 视频流接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/stream/start` | 启动视频流检测 |
| POST | `/api/stream/stop` | 停止视频流 |
| GET | `/api/stream/status` | 获取视频流状态 |
| GET | `/api/stream/feed` | 获取 MJPEG 视频流 |
| POST | `/api/detect/toggle` | 切换 YOLO 检测开关 |

### 摄像头管理接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/cameras` | 获取摄像头列表（支持 include_deleted 参数） |
| POST | `/api/cameras` | 创建摄像头 |
| PUT | `/api/cameras/<id>` | 更新摄像头配置 |
| DELETE | `/api/cameras/<id>` | 软删除摄像头（保留事件记录） |

### 事件接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/events` | 多维度查询事件（分页） |
| GET | `/api/events/recent` | 最近事件 |
| GET | `/api/events/<id>` | 事件详情 |
| GET | `/api/events/<id>/screenshot` | 事件截图 |
| PUT | `/api/events/<id>/status` | 更新事件状态（pending / processed） |
| GET | `/api/events/types` | 事件类型列表 |
| GET | `/api/alerts/today` | 今日告警列表 |

## 异常行为类型

| 英文名称 | 中文名称 | 类型 | 来源 |
|----------|----------|------|------|
| fall down | 摔倒 | 异常 | YOLO 模型直接输出 |
| stand person | 站立人员 | 正常 | YOLO 模型直接输出 |
| crowd_gathering | 人群聚集 | 异常 | DBSCAN 聚类算法生成 |

## 检测算法说明

### 摔倒延迟告警

摔倒检测启用延迟确认机制，核心流程：

1. YOLO 检测到 `fall down` 的边框
2. 基于网格签名生成位置标识，通过 IoU 匹配跟踪同一位置的摔倒状态
3. 只有当摔倒状态持续超过 `FALL_DOWN_DELAY_THRESHOLD`（默认 3 秒）后才确认
4. 确认后再经冷却时间检查（默认 5 秒），避免短时间内重复告警
5. 如果摔倒区域检测到 `stand person` 站立人员，自动清除该摔倒状态

### 人群聚集检测

基于 DBSCAN 聚类算法对人员脚部位置进行空间聚类：

1. 提取所有检测到的人员（摔倒 + 站立）的脚底中心点坐标
2. 使用 `DBSCAN`（eps=100, min_samples=5）进行空间聚类
3. 基于网格化聚类签名跟踪同一区域的聚集状态
4. 持续超过 `CROWD_DURATION_THRESHOLD`（默认 3 秒）后触发告警
5. 配合冷却时间（默认 5 秒）和边界框平滑处理，降低抖动

### 自定义模型支持（DySample）

系统通过 `updownsample/` 目录将 DySample 动态上采样模块注册到 `ultralytics.nn.updownsample` 命名空间。加载自定义模型时：

1. 在导入 ultralytics 前，先将本地 `updownsample` 模块注入 `sys.modules`
2. 使用安全的 PyTorch 权重加载策略（`weights_only=False`）
3. 支持模型融合（`fuse()`）以加速 GPU 推理

## 配置参数速览

| 参数 | 默认值 | 说明 |
|------|--------|------|
| MODEL_PATH | models/best_YOLO11n.pt | 模型权重路径 |
| CONFIDENCE_THRESHOLD | 0.45 | 通用检测置信度阈值 |
| CROWD_CONFIDENCE_THRESHOLD | 0.55 | 人群检测置信度阈值 |
| FALL_DOWN_CONFIDENCE_THRESHOLD | 0.65 | 摔倒检测置信度阈值 |
| CROWD_EPS | 100 | DBSCAN 邻域半径（像素） |
| CROWD_MIN_SAMPLES | 5 | 最少聚集人数 |
| CROWD_DURATION_THRESHOLD | 3.0 | 人群聚集持续时间阈值（秒） |
| CROWD_COOLDOWN | 5.0 | 人群报警冷却时间（秒） |
| FALL_DOWN_DELAY_THRESHOLD | 3.0 | 摔倒持续确认阈值（秒） |
| FALL_DOWN_COOLDOWN | 5.0 | 摔倒报警冷却时间（秒） |
| FALL_DOWN_IOU_THRESHOLD | 0.3 | 摔倒位置匹配 IoU 阈值 |
| VIDEO_RESOLUTION_SCALE | 1.0 | 视频分辨率缩放因子 |

## 数据库表结构

### camera 表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 自增主键 |
| name | VARCHAR(100) | 摄像头名称 |
| url | VARCHAR(512) | 视频源地址 |
| location | VARCHAR(255) | 位置描述 |
| status | VARCHAR(20) | 状态：running / stopped / deleted |
| source_type | VARCHAR(20) | 视频源类型：rtsp / file |

### events 表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 自增主键 |
| camera_id | INT | 关联摄像头ID（外键） |
| anomaly_type | VARCHAR(50) | 异常类型 |
| confidence | FLOAT | 置信度（0.0~1.0） |
| screenshot_path | VARCHAR(512) | 截图路径 |
| status | VARCHAR(20) | 状态：pending / processed |
| created_at | DATETIME | 创建时间（已建立索引） |

## 技术栈

- **框架**: Flask 3.0
- **ORM**: Flask-SQLAlchemy
- **数据库**: MySQL (PyMySQL)
- **目标检测**: YOLO (Ultralytics 8.1)
- **自定义模块**: DySample 动态上采样
- **聚类算法**: DBSCAN (scikit-learn)
- **图像处理**: OpenCV 4.9, Pillow
- **异步支持**: Eventlet
- **系统监控**: psutil
- **生产部署**: Gunicorn + Eventlet
