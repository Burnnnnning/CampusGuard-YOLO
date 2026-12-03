# GraduationProjectCode

**题目：基于改进 YOLO 的高校校园监控异常行为检测系统**

一套面向校园安防场景的智能监控系统，以前后端分离架构为基础，以改进 YOLO 为检测核心，结合 DBSCAN 人群聚类和时序告警逻辑，实现从视频接入、异常识别、事件存储到历史查询的完整演示链路。

## 项目结构

```
GraduationProjectCode/
├── frontend/          # Vue 3 前端管理界面
├── backend/           # Flask 后端服务
├── PROJECT_OVERVIEW.md  # 项目整体概述
└── README.md          # 本文件
```

## 快速导航

| 文档 | 说明 |
|------|------|
| [项目概述总结](PROJECT_OVERVIEW.md) | 项目定位、架构、模块划分、算法逻辑等完整概述 |
| [后端 README](backend/README.md) | 后端服务快速开始、API 接口、配置参数、数据库设计 |
| [前端 README](frontend/README.md) | 前端项目结构、页面说明、开发指引 |

## 核心功能

- **多摄像头管理** — 支持 RTSP 网络流和本地视频文件，独立启停、软删除
- **异常行为检测** — 实时识别摔倒行为（YOLO 模型直接输出）
- **人群聚集检测** — 基于 DBSCAN 空间聚类 + 时间平滑算法
- **延迟告警机制** — 持续确认 + 冷却时间，有效降低误报
- **事件归档** — 自动截图、入库、支持多维度历史查询

## 技术架构

```
前端 (Vue 3 + Element Plus)  ←→  后端 (Flask + SQLAlchemy)  ←→  MySQL
                                       ↓
                                 YOLO 模型推理
                                 (Ultralytics)
                                       ↓
                               DBSCAN 聚类 + 时序告警
```

## 快速开始

### 1. 启动后端

```bash
cd backend
pip install -r requirements.txt
# 配置 MySQL 数据库并导入 init_database.sql
python run.py
```

详见 [后端 README](backend/README.md)

### 2. 启动前端

```bash
cd frontend
npm install
npm run dev
```

详见 [前端 README](frontend/README.md)
