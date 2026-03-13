"""
Flask 应用初始化
"""
from flask import Flask
from flask_cors import CORS
from app.config import get_config
from app.models import db
from app.routes import stream_bp, events_bp, system_bp
from app.utils import CustomJSONProvider
from app.utils.db_database import init_database


def create_app(config_name=None):
    """
    创建 Flask 应用

    Args:
        config_name: 配置名称 (development/production/testing)

    Returns:
        Flask 应用实例
    """
    app = Flask(__name__)

    # 加载配置
    config = get_config(config_name)
    app.config.from_object(config)

    # 初始化数据库
    init_database(app)

    # 注册蓝图
    app.register_blueprint(stream_bp, url_prefix='/stream')
    app.register_blueprint(events_bp, url_prefix='/events')
    app.register_blueprint(system_bp, url_prefix='/system')

    # 启用 CORS
    CORS(app, resources={
        r"/*": {
            "origins": config.CORS_ORIGINS
        }
    })

    # 设置自定义 JSON 提供器
    app.json = CustomJSONProvider(app)

    # 根路径健康检查
    @app.route('/')
    def index():
        return make_response_data(
            message='YOLO校园监控异常行为检测系统',
            data={
                'name': 'YOLO校园监控异常行为检测系统',
                'version': '2.0.0',
                'architecture': 'Three-tier (routes → services → models)'
            }
        )

    # 404 处理
    @app.errorhandler(404)
    def not_found(error):
        return make_response_error(404, '请求的资源不存在')

    # 500 处理
    @app.errorhandler(500)
    def internal_error(error):
        return make_response_error(500, '服务器内部错误')

    return app


# 导入工具函数以便在路由中使用
from app.utils import make_response_data, make_response_error
