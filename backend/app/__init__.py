"""
Flask应用初始化
"""
from flask import Flask
from flask_cors import CORS
from app.api import api_bp

def create_app():
    """创建Flask应用"""
    app = Flask(__name__)

    # 启用CORS跨域
    CORS(app)

    # 注册API蓝图
    app.register_blueprint(api_bp, url_prefix='/api')

    # 健康检查
    @app.route('/')
    def index():
        return {'code': 200, 'message': 'YOLO校园监控异常行为检测系统'}

    return app
