# YOLO校园监控异常行为检测系统 - 前端

## 项目简介

基于Vue 3开发的智能视频监控与异常检测系统前端，实现实时视频流展示、异常行为报警、历史事件查询等功能。

## 技术栈

- Vue 3 (Composition API)
- Vue Router 4
- Pinia
- Vite
- Element Plus
- Axios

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
├── api/              # API接口封装
├── assets/           # 静态资源
├── components/       # 公共组件
├── router/           # 路由配置
├── stores/           # 状态管理
├── styles/           # 全局样式
├── utils/            # 工具函数
├── views/            # 页面组件
├── App.vue           # 根组件
└── main.js           # 入口文件
```

## 环境变量

- `.env.development` - 开发环境配置
- `.env.production` - 生产环境配置

## 后端API配置

开发环境后端地址：http://localhost:5000/api

## 开发注意事项

1. 确保后端服务已启动（Flask服务）
2. 视频流使用MJPEG格式，通过`<img>`标签直接展示
3. 告警功能需要准备alert.mp3音频文件放置在public目录
