# YOLO校园监控异常行为检测系统 v2.0

基于改进YOLO的高校校园监控异常行为检测系统后端服务。

> **架构升级**: 采用现代化三层架构 (routes → services → models)，使用 Flask-SQLalchemy ORM，支持 MySQL 数据库。

## 核心功能

1. **视频流接入** - 接收RTSP视频流并进行实时展示
2. **异常行为检测** - 实时识别"摔倒"、"人群聚集"、"打架"、"奔跑"等异常行为
3. **智能报警** - 检测到异常时自动触发报警，记录事件
4. **事件归档** - 自动保存异常事件截图和结构化日志
5. **历史查询** - 支持按摄像头、类型、时间范围查询历史事件
6. **事件管理** - 支持标记已处理、删除事件、统计分析

## 项目架构

```
backend/
├── app/
│   ├── __init__.py           # Flask应用工厂
│   ├── config.py             # 配置管理（支持多环境）
│   ├── models.py             # SQLAlchemy ORM 模型
│   ├── routes/               # 路由层（API端点）
│   │   ├── __init__.py
│   │   ├── stream.py        # 视频流相关路由
│   │   ├── events.py        # 事件查询路由
│   │   └── system.py        # 系统信息路由
│   ├── services/             # 业务逻辑层
│   │   ├── __init__.py
│   │   ├── stream_service.py   # 视频流管理服务
│   │   ├── detector_service.py  # YOLO检测服务
│   │   └── event_service.py    # 事件业务服务
│   ├── core/                 # 核心模块
│   │   └── detector.py       # YOLO模型封装
│   └── utils/                # 工具类
│       ├── response_util.py      # 响应格式化
│       ├── my_custom_json_encoder.py  # JSON编码器
│       └── db_database.py          # 数据库工具
├── database/                 # 数据库相关
│   └── init.sql             # MySQL初始化脚本
├── models/                   # YOLO模型文件目录
├── logs/                     # 日志目录
├── screenshots/             # 截图保存目录
├── requirements.txt          # Python依赖
├── run.py                   # 启动文件
└── README.md
```

## 架构设计

### 三层架构

```
┌─────────────────────────────────────────────┐
│              Routes Layer                   │  ← API 路由、参数验证、响应格式化
│         (app/routes/*.py)                   │
├─────────────────────────────────────────────┤
│            Services Layer                   │  ← 业务逻辑、数据处理、事务管理
│        (app/services/*.py)                  │
├─────────────────────────────────────────────┤
│             Models Layer                    │  ← 数据模型、ORM 定义
│           (app/models.py)                    │
├─────────────────────────────────────────────┤
│             Database                        │  ← MySQL / SQLite
└─────────────────────────────────────────────┘
```

### 依赖关系

- Routes → Services (调用服务层)
- Services → Models (操作数据模型)
- Utils → 被各层引用 (通用工具)

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 数据库配置

#### 使用 MySQL (推荐)

```bash
# 创建数据库
mysql -u root -p -e "CREATE DATABASE yolo_detection CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

# 导入初始化脚本
mysql -u root -p yolo_detection < database/init.sql

# 配置环境变量
# 通过设置系统环境变量来配置数据库连接信息
# 例如在 Windows 上：
# set MYSQL_USER=root
# set MYSQL_PASSWORD=your-password
# set MYSQL_HOST=localhost
# set MYSQL_PORT=3306
# set MYSQL_DATABASE=yolo_detection
# 或者使用 DATABASE_URL
# set DATABASE_URL=mysql+pymysql://root:password@localhost:3306/yolo_detection?charset=utf8mb4
```

### 3. 放置模型文件

将训练好的 `best.pt` 模型文件放置到 `models/` 目录下。

### 4. 启动服务

```bash
# 开发环境
python run.py

# 生产环境
gunicorn -w 4 -b 0.0.0.0:5000 -k eventlet run:app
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

### 事件查询接口

| 方法     | 路径                          | 说明      |
| ------ | --------------------------- | ------- |
| GET    | `/events`                   | 查询异常事件  |
| GET    | `/events/<event_id>`        | 获取事件详情  |
| POST   | `/events/<event_id>/handle` | 标记事件已处理 |
| DELETE | `/events/<event_id>`        | 删除事件    |
| GET    | `/events/statistics`        | 获取事件统计  |

### 系统接口

| 方法  | 路径               | 说明     |
| --- | ---------------- | ------ |
| GET | `/`              | 系统欢迎页  |
| GET | `/system/info`   | 获取系统信息 |
| GET | `/system/health` | 健康检查   |
| GET | `/system/config` | 获取系统配置 |

## 使用示例

### 启动视频流检测

```bash
curl -X POST http://localhost:5000/stream/start \
  -H "Content-Type: application/json" \
  -d '{
    "camera_id": 1,
    "rtsp_url": "rtsp://username:password@192.168.1.100:554/stream1",
    "location": "教学楼"
  }'
```

**响应:**

```json
{
  "code": 200,
  "message": "视频流启动成功"
}
```

### 获取MJPEG视频流

在HTML中使用 `<img>` 标签直接播放：

```html
<img src="http://localhost:5000/stream/1/feed">
```

### 查询历史事件

```bash
curl "http://localhost:5000/events?camera_id=1&limit=10"
```

**响应:**

```json
{
  "code": 200,
  "message": "success",
  "data": [
    {
      "id": 1,
      "camera_id": 1,
      "anomaly_type": "fall",
      "confidence": 0.95,
      "location": "教学楼",
      "screenshot_path": "/screenshots/cam1_20240313_123456.jpg",
      "handled": false,
      "created_at": "2024-03-13T12:34:56"
    }
  ]
}
```

### 标记事件已处理

```bash
curl -X POST http://localhost:5000/events/1/handle \
  -H "Content-Type: application/json" \
  -d '{"handled": true}'
```

## Vue 3前端调用示例

```javascript
import axios from 'axios'

const api = axios.create({
  baseURL: 'http://localhost:5000',
  timeout: 60000
})

// 启动视频流
await api.post('/stream/start', {
  camera_id: 1,
  rtsp_url: 'rtsp://...',
  location: '教学楼'
})

// 获取视频流地址（用于video标签）
const streamUrl = `http://localhost:5000/stream/1/feed`

// 查询历史事件
const events = await api.get('/events', {
  params: { camera_id: 1, limit: 10 }
})

// 标记事件已处理
await api.post(`/events/${eventId}/handle`, { handled: true })
```

## 异常行为类型

系统支持检测的异常行为：

- `fall` - 摔倒
- `crowd` - 人群聚集
- `fight` - 打架
- `run` - 奔跑

## 环境变量配置

| 变量名             | 说明         | 默认值             |
| --------------- | ---------- | --------------- |
| SECRET\_KEY     | Flask密钥    | 需修改             |
| MYSQL\_USER     | MySQL用户名   | root            |
| MYSQL\_PASSWORD | MySQL密码    | 需修改             |
| MYSQL\_HOST     | MySQL地址    | localhost       |
| MYSQL\_PORT     | MySQL端口    | 3306            |
| MYSQL\_DATABASE | 数据库名       | yolo\_detection |
| DATABASE\_URL   | 完整数据库连接字符串 | -               |

## 数据库表结构

### cameras 表

| 字段          | 类型           | 说明        |
| ----------- | ------------ | --------- |
| id          | INT          | 自增主键      |
| camera\_id  | INT          | 摄像头ID（唯一） |
| rtsp\_url   | VARCHAR(512) | RTSP视频流地址 |
| location    | VARCHAR(255) | 摄像头位置     |
| status      | VARCHAR(20)  | 状态        |
| created\_at | DATETIME     | 创建时间      |
| updated\_at | DATETIME     | 更新时间      |

### events 表

| 字段                | 类型           | 说明    |
| ----------------- | ------------ | ----- |
| id                | INT          | 自增主键  |
| camera\_id        | INT          | 摄像头ID |
| anomaly\_type     | VARCHAR(50)  | 异常类型  |
| confidence        | FLOAT        | 置信度   |
| location          | VARCHAR(255) | 位置    |
| screenshot\_path  | VARCHAR(512) | 截图路径  |
| video\_clip\_path | VARCHAR(512) | 视频路径  |
| handled           | BOOLEAN      | 是否已处理 |
| created\_at       | DATETIME     | 创建时间  |

## 注意事项

1. **模型文件**: 确保 `best.pt` 模型文件与代码兼容
2. **网络配置**: RTSP流地址需要正确配置网络访问权限
3. **资源占用**: 视频流检测会占用CPU/GPU资源
4. **GPU加速**: 建议使用GPU加速以提高检测性能
5. **生产部署**: 生产环境请使用 Gunicorn + Nginx 部署
6. **数据库**: 生产环境推荐使用 MySQL，开发环境可使用 SQLite

## 更新日志

### v2.0.0 (2024-03-13)

- ✨ 架构升级为三层架构 (routes → services → models)
- ✨ 使用 Flask-SQLAlchemy ORM 替代原生 SQL
- ✨ 支持 MySQL 数据库
- ✨ 新增事件管理功能（标记、删除、统计）
- ✨ 统一 API 响应格式
- ✨ 优化代码组织和可维护性
- 📝 完善文档和注释

### v1.0.0

- 初始版本
- 基础视频流接入和YOLO检测功能

