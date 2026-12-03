# 项目概述总结

## 1. 项目定位

这个项目的题目是**基于改进 YOLO 的高校校园监控异常行为检测系统**。目标不是单纯做一个目标检测模型，而是做一套完整的校园安防闭环系统，把以下能力串起来：

- 监控视频接入
- 异常行为检测
- 告警触发
- 事件归档
- 历史查询

当前项目重点覆盖的异常行为主要有两类：

- `摔倒`
- `人群聚集`

从工程形态上看，它是一个**前后端分离**的毕业设计项目。

## 2. 项目整体结构

仓库根目录主要分为两部分：

- `frontend/`：前端管理界面
- `backend/`：后端接口、视频流处理、模型推理、数据库交互

此外，根目录下还有：

- `README.md`：项目总标题说明
- `PROJECT_OVERVIEW.md`：本文档，项目整体概述
- `.gitignore`：Git 忽略规则

## 3. 技术栈

### 前端

- Vue 3 (Composition API)
- Vite 5
- Element Plus
- Axios
- Pinia
- Vue Router 4
- dayjs
- mitt (事件总线)
- Sass

### 后端

- Flask 3.0
- Flask-SQLAlchemy
- Flask-CORS
- PyMySQL
- cryptography
- OpenCV 4.9
- Ultralytics YOLO 8.1
- NumPy
- Pillow
- scikit-learn (DBSCAN 聚类)
- scipy
- psutil (系统监控)
- Gunicorn + Eventlet (生产部署)

### 数据库

- MySQL (utf8mb4)

### 算法与推理

- YOLO 模型推理（支持多模型切换）
- DySample 动态上采样模块（模型改进组件）
- DBSCAN 空间聚类（人群聚集检测）
- IoU 位置匹配（摔倒持续性判断）
- 基于时间持续性的告警逻辑

## 4. 系统架构理解

这个项目可以理解成三层协作：

1. **前端展示层**  
   负责监控大屏、历史事件查询、摄像头配置、告警展示。

2. **后端业务层**  
   负责视频流接入、帧读取、模型推理、事件生成、截图保存、数据库增删改查。

3. **模型推理层**  
   在后端代码中集成了对自定义 YOLO 模型的支持（包括 DySample 改进版），通过注册自定义模块使 ultralytics 能正确加载改进后的权重文件。

## 5. 后端核心工作流

后端不是"收到一次请求就推一次理"的简单接口，而是持续运行的视频流处理服务。

大致流程如下：

1. 前端发起摄像头启动请求
2. 后端根据摄像头配置打开 RTSP 流或本地视频文件
3. 后端线程持续读取视频帧，放入帧队列
4. 检测线程按跳帧策略（每 3 帧检测一次）执行 YOLO 推理
5. 检测结果用于两件事：
   - 实时绘制在视频流画面上返回前端（MJPEG 格式）
   - 触发异常事件写入数据库并保存截图（异步事件队列处理）
6. 前端轮询接口展示最新告警和历史事件

这种设计说明项目已经不只是算法脚本，而是一个可演示的业务系统。

## 6. 后端模块划分

后端主要在 `backend/app/` 下组织：

### 6.1 应用初始化

- `__init__.py`

负责创建 Flask 应用（工厂函数模式）、加载配置、注册蓝图、初始化数据库和跨域支持。

### 6.2 配置管理

- `config.py`

统一管理：

- 数据库连接（支持环境变量覆盖）
- 模型路径（默认使用 `best_YOLO11n.pt`）
- 置信度阈值（通用 0.45、人群 0.55、摔倒 0.65）
- GPU/CPU 配置（自动检测 CUDA 可用性）
- RTSP/视频流参数
- 人群聚集检测行为参数（DBSCAN eps、min_samples、持续时间、冷却时间等）
- 摔倒延迟检测参数（持续阈值、冷却时间、IoU 阈值等）

### 6.3 数据模型

- `models.py`

定义两张核心表的 ORM 模型：

- `Camera`：摄像头信息（支持软删除，status 包含 running / stopped / deleted）
- `Event`：异常事件信息（关联 camera_id，支持 pending / processed 状态流转）

### 6.4 路由层

位于 `routes/`，主要分为：

- `stream.py`：视频流相关接口（启动/停止/状态/MJPEG流/检测开关/阈值调整）
- `camera.py`：摄像头管理接口（CRUD + 软删除，支持 include_deleted 查询）
- `events.py`：事件查询与处理接口（多维度查询/详情/截图/状态更新/今日告警）
- `system.py`：系统健康检查接口

### 6.5 服务层

位于 `services/`，是这个项目最核心的部分：

- `stream_service.py`：多摄像头流管理、线程管理、帧队列、检测队列、事件队列异步处理
- `detector_service.py`：YOLO 模型加载（单例）、推理、检测框绘制、自定义模块注册（支持 DySample 改进模型）
- `event_service.py`：截图保存（带中文标注）、事件入库、事件查询（分页+统计）
- `crowd_service.py`：人群聚集检测（DBSCAN 聚类 + 时间平滑 + 冷却机制 + 边界框平滑）
- `fall_down_service.py`：摔倒延迟告警（位置跟踪 + IoU 匹配 + 持续时间确认 + 站立恢复检测）

### 6.6 自定义模块

- `updownsample/`：包含 DySample 动态上采样模块，作为 ultralytics 自定义组件注册到系统中，使改进后的 YOLO 模型能够正常加载推理。

### 6.7 工具层

- `utils/response_util.py`：统一 API 响应格式
- `utils/my_custom_json_encoder.py`：自定义 JSON 序列化器（支持 datetime、bytes 等类型）

## 7. 异常检测逻辑

### 7.1 摔倒检测

摔倒不是简单"检测到一次就立刻报警"，而是做了**持续时间确认**：

- 基于网格签名 + IoU 匹配跟踪同一位置的摔倒状态
- 如果某个位置在一段时间内持续处于 `fall down` 状态（默认 3 秒）
- 超过设定阈值后，才真正触发告警
- 同时检测站立人员，若摔倒区域出现站立人员则清除该摔倒状态
- 配合冷却时间（默认 5 秒），避免短时间内重复告警

这样做的目的，是减少瞬时误检。

### 7.2 人群聚集检测

人群聚集不是模型直接输出的类别，而是后处理计算出来的：

1. 先通过 YOLO 检测出人员（`fall down` + `stand person`）
2. 提取每个人的脚底中心点坐标
3. 用 `DBSCAN` 做空间聚类
4. 判断同一聚类人数是否达到阈值（默认 5 人）
5. 再结合持续时间阈值决定是否触发告警
6. 基于网格化聚类签名跟踪聚集状态
7. 边界框做平滑处理以减少抖动

所以这个项目的检测能力，本质上是：

- **YOLO 模型检测** → 人员定位
- **DBSCAN 空间聚类** → 人群识别
- **时序状态跟踪** → 误报过滤

三者叠加形成最终结果。

## 8. 事件归档机制

当系统确认异常后，会执行以下归档动作：

- 从当前视频帧截取图像
- 在截图中用 Pillow 绘制中文标注的检测框
- 将截图保存到 `backend/screenshots/events/`
- 通过异步事件队列将事件信息写入数据库

事件记录通常包括：

- 摄像头 ID
- 异常类型（中文名称，如"摔倒"、"人群聚集"）
- 置信度
- 截图路径
- 状态（pending / processed）
- 创建时间

这使得系统具备基本的可追溯性。

## 9. 数据库设计

数据库初始化脚本位于 `backend/init_database.sql`。

当前核心只有两张表：

### 9.1 `camera`

保存摄像头信息：

- 名称
- 视频源地址
- 位置
- 状态（running / stopped / deleted）
- 来源类型（rtsp / file）

包含两条初始种子数据：操场入口、教学楼走廊。

### 9.2 `events`

保存异常事件：

- 摄像头 ID（外键关联 camera 表，级联删除/更新）
- 异常类型
- 置信度
- 截图路径
- 状态（pending / processed）
- 创建时间（已建立索引）

## 10. 前端功能理解

前端主要有两个页面：

### 10.1 监控大屏

对应文件：

- `src/views/Monitor.vue`

主要功能：

- 多路摄像头网格展示
- 启动/停止视频流（每个摄像头独立控制）
- 添加摄像头（支持视频文件或 RTSP 流）
- 编辑摄像头配置
- 删除摄像头
- 查看最新告警（按待处理/已处理分 tab 展示）
- 将告警标记为"已处理"或"待处理"
- 顶部状态栏显示系统在线状态、活跃流数量、今日告警数

### 10.2 历史查询

对应文件：

- `src/views/History.vue`

主要功能：

- 按摄像头级联选择器查询（摄像头名称 → 位置）
- 按事件类型查询
- 按时间范围查询（支持快捷选项：今天、最近7天等）
- 按置信度滑块筛选
- 统计卡片展示（总记录数、摔倒事件数、聚集事件数、平均置信度）
- 事件列表分页展示
- 事件详情弹窗（含截图预览、检测信息、摄像头信息）

## 11. 前端交互方式

前端通过 Axios 调后端 REST 接口，开发环境由 Vite 代理 `/api` 到后端 `5000` 端口。

当前实时告警展示，主要依赖：

- 定时轮询健康状态
- 定时轮询最新事件

MJPEG 视频流通过 `<img>` 标签直接展示，无需额外播放器。

## 12. 模型支持

后端 `models/` 目录存放 YOLO 模型权重文件：

- `best.pt` — 基础模型
- `best_DySample.pt` — 集成 DySample 动态上采样的改进模型
- `best_YOLO11n.pt` — 基于 YOLO11n 的模型（当前默认配置）

默认配置使用 `best_YOLO11n.pt`，通过 `config.py` 中的 `MODEL_PATH` 可切换。

系统通过 `updownsample/` 模块将 DySample 注册到 `ultralytics.nn.updownsample` 命名空间，使改进模型能够被 ultralytics 正确加载。

## 13. 当前项目的真实完成度

从代码来看，这个项目已经具备比较完整的主链路：

- 有前端页面（Monitor + History 两大页面）
- 有后端 RESTful API（4 个蓝图模块）
- 有数据库（MySQL + SQLAlchemy ORM）
- 有视频流处理（多摄像头 + MJPEG 输出）
- 有模型推理（YOLO + 自定义模块支持）
- 有事件落库（异步事件队列处理）
- 有历史查询（多维度筛选 + 分页 + 统计）
- 有截图归档（中文标注检测框）

它是一个**可演示、可答辩的毕业设计原型**，主要特点：

- 已从早期单摄像头模式演进为完整的多摄像头架构
- 告警逻辑成熟：延迟确认 + 冷却机制 + 状态恢复检测
- 人群检测精度好：网格签名跟踪 + 边界框平滑 + 动态 Y 轴偏移
- 前端 UI 完善：Element Plus + 级联选择器 + 统计卡片 + 分页列表

## 14. 如何快速理解这个项目

如果要快速抓住项目主线，建议先看以下文件：

### 后端

- `backend/app/services/stream_service.py` — 多摄像头流管理核心
- `backend/app/services/detector_service.py` — YOLO 检测与自定义模块注册
- `backend/app/services/event_service.py` — 事件创建与查询
- `backend/app/services/crowd_service.py` — 人群聚集检测算法
- `backend/app/services/fall_down_service.py` — 摔倒延迟告警算法
- `backend/app/config.py` — 所有配置参数

### 前端

- `frontend/src/views/Monitor.vue` — 监控大屏页面
- `frontend/src/views/History.vue` — 历史查询页面
- `frontend/src/components/monitor/VideoStream.vue` — 视频流组件
- `frontend/src/components/common/EventList.vue` — 事件列表组件

### 文档

- `backend/README.md` — 后端系统详细说明
- `frontend/README.md` — 前端项目说明

## 15. 一句话总结

这个项目本质上是一套面向校园安防场景的智能监控系统原型：以前后端分离架构为基础，以改进 YOLO（支持 DySample 等自定义模块）为检测核心，结合 DBSCAN 人群聚类和时序告警逻辑，实现了从视频接入、异常识别、事件存储到历史查询的完整演示链路。
