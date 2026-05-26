# -*- coding: utf-8 -*-
"""
Flask 应用初始化模块

通过工厂函数模式创建和配置 Flask 应用实例，负责：
1. 加载全局配置类 Config
2. 初始化数据库连接 db
3. 注册所有 API 蓝图路由 (stream_bp, events_bp, system_bp, camera_bp)
4. 启用跨域支持 CORS
5. 设置自定义 JSON 序列化器 CustomJSONProvider
"""
from flask import Flask
from flask_cors import CORS
from .config import Config
from .models import db
from .routes import stream_bp, events_bp, system_bp, camera_bp
from .utils.my_custom_json_encoder import CustomJSONProvider

def create_app():
    """
    创建并配置 Flask 应用实例（工厂函数模式）

    采用工厂函数而非全局 app 实例的好处：
    - 支持同一进程中创建多个独立应用（如测试环境使用不同配置）
    - 延迟实例化，避免导入时即执行初始化代码

    Returns:
        Flask: 配置完成的 Flask 应用实例
    """
    # 创建 Flask 应用实例
    app = Flask(__name__)

    # 从 Config 类加载所有配置项（数据库、模型、视频流等）
    app.config.from_object(Config)

    # 将 SQLAlchemy 实例绑定到 Flask 应用，使其可以使用 app.config 中的数据库连接信息
    db.init_app(app)

    # 注册四个功能模块的蓝图路由
    app.register_blueprint(stream_bp)    # 视频流相关接口
    app.register_blueprint(events_bp)    # 异常事件相关接口
    app.register_blueprint(system_bp)    # 系统管理相关接口
    app.register_blueprint(camera_bp)    # 摄像头管理相关接口

    # 启用跨域资源共享，允许前端（通常运行在不同端口）调用后端 API
    CORS(app)

    # 替换 Flask 默认 JSON 编码器，支持 datetime、bytes 等特殊类型的序列化
    app.json = CustomJSONProvider(app)

    return app
