# YOLO校园监控异常行为检测系统 - 前端

## 项目简介

基于 Vue 3 开发的智能视频监控与异常检测系统前端，实现实时视频流展示、多摄像头管理、异常行为报警、历史事件查询等功能。

## 技术栈

- Vue 3 (Composition API)
- Vue Router 4
- Pinia (状态管理)
- Vite 5
- Element Plus
- Axios
- dayjs (日期处理)
- mitt (事件总线)
- Sass (CSS 预处理)

## 安装依赖

```bash
npm install
```

## 开发模式

```bash
npm run dev
```

访问 http://localhost:3000

## 构建生产版本

```bash
npm run build
```

## 项目结构

```
src/
├── api/              # API 接口封装
│   ├── index.js      # Axios 实例（http 导出）
│   ├── event.js      # 事件相关接口
│   ├── stream.js     # 视频流与摄像头接口
│   └── system.js     # 系统健康检查接口
├── components/       # 公共组件
│   ├── common/       # 通用组件
│   │   ├── AlertDialog.vue   # 告警详情弹窗
│   │   ├── AppHeader.vue     # 顶部导航栏
│   │   ├── AppLayout.vue     # 页面布局容器
│   │   └── EventList.vue     # 事件列表组件
│   └── monitor/      # 监控页面组件
│       └── VideoStream.vue   # 视频流展示组件
├── constants/        # 常量定义
│   └── index.js      # 分页配置、颜色映射等
├── router/           # 路由配置
│   └── index.js      # 路由定义与守卫
├── styles/           # 全局样式
│   └── index.scss
├── utils/            # 工具函数
│   ├── format.js     # 时间、置信度等格式化
│   └── http.js       # Axios 实例配置
├── views/            # 页面组件
│   ├── Monitor.vue   # 监控大屏页面
│   └── History.vue   # 历史查询页面
├── App.vue           # 根组件
└── main.js           # 入口文件
```

## 页面说明

### 监控大屏 (`/monitor`)

- 多路摄像头网格展示，每路独立启停
- 添加/编辑/删除摄像头，支持视频文件和 RTSP 流
- 最新告警面板，按待处理/已处理分 tab 展示
- 告警状态流转：待处理 ↔ 已处理
- 顶部状态栏：系统在线状态、活跃流数量、今日告警数

### 历史查询 (`/history`)

- 摄像头级联选择器（名称 → 位置）
- 事件类型下拉筛选
- 时间范围选择（支持快捷选项）
- 置信度滑块筛选
- 统计卡片（总数、摔倒数、聚集数、平均置信度）
- 事件详情弹窗（截图预览 + 检测信息）

## 环境变量

- `.env.development` — 开发环境配置
- `.env.production` — 生产环境配置

## 后端 API 配置

开发环境后端地址：`http://localhost:5000/api`

Vite 开发服务器自动代理 `/api` 请求到后端 5000 端口。

## 视频流展示方式

视频流使用 MJPEG 格式，通过 `<img>` 标签直接展示，无需额外视频播放器依赖。
