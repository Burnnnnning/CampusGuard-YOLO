"""
系统配置 - 支持开发/生产环境切换
"""
import os
from datetime import timedelta

basedir = os.path.abspath(os.path.dirname(__file__))


class Config:
    """基础配置"""

    # Flask 配置
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'yolo-detection-secret-key-change-in-production'
    DEBUG = False  # 默认关闭调试模式

    # ========== 数据库配置 ==========
    # MySQL 配置 (生产环境)
    MYSQL_USER = os.environ.get('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', 'password')
    MYSQL_HOST = os.environ.get('MYSQL_HOST', 'localhost')
    MYSQL_PORT = os.environ.get('MYSQL_PORT', '3306')
    MYSQL_DATABASE = os.environ.get('MYSQL_DATABASE', 'yolo_detection')

    # SQLite 配置 (开发环境，作为 fallback)
    SQLITE_DATABASE_PATH = os.path.join(basedir, '..', 'detection.db')

    # 数据库连接字符串（优先使用 MySQL）
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}?charset=utf8mb4"

    # 如果 MySQL 不可用，会自动切换到 SQLite
    SQLALCHEMY_BINDS = {
        'sqlite': f'sqlite:///{SQLITE_DATABASE_PATH}'
    }

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_size': 10,
        'pool_recycle': 3600,
        'pool_pre_ping': True
    }

    # ========== YOLO 模型配置 ==========
    MODEL_PATH = os.path.join(basedir, '..', 'models', 'best.pt')
    CONFIDENCE_THRESHOLD = 0.5

    # 类别定义（根据训练模型的data.yaml配置）
    # 类别数量: 2
    # 类别名称: ['fall down', 'stand person']
    MODEL_CLASSES = {
        'fall down': '摔倒',
        'stand person': '站立人员'
    }

    # 异常行为定义（需要触发告警的类别）
    ANOMALY_CLASSES = {
        'fall down': '摔倒'
    }

    # 正常行为定义（不需要触发告警的类别）
    NORMAL_CLASSES = {
        'stand person': '站立人员'
    }

    # ========== 视频流配置 ==========
    RTSP_TIMEOUT = 10
    MAX_STREAMS = 5
    STREAM_FRAME_RATE = 30

    # ========== 存储配置 ==========
    SCREENSHOT_DIR = os.path.join(basedir, '..', 'screenshots')
    LOG_DIR = os.path.join(basedir, '..', 'logs')

    # ========== CORS 配置 ==========
    CORS_ORIGINS = os.environ.get('CORS_ORIGINS', '*')

    # ========== 其他配置 ==========
    JSON_AS_ASCII = False  # 支持中文
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB

    # 确保目录存在
    os.makedirs(SCREENSHOT_DIR, exist_ok=True)
    os.makedirs(LOG_DIR, exist_ok=True)


class DevelopmentConfig(Config):
    """开发环境配置"""
    DEBUG = True
    TESTING = False
    # 开发环境优先使用 SQLite，方便调试
    SQLALCHEMY_DATABASE_URI = f'sqlite:///{Config.SQLITE_DATABASE_PATH}'


class ProductionConfig(Config):
    """生产环境配置"""
    DEBUG = False
    TESTING = False
    # 生产环境使用 MySQL
    pass


class TestingConfig(Config):
    """测试环境配置"""
    DEBUG = True
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'


# 配置字典
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}

# 获取当前配置
def get_config(env=None):
    """获取配置对象"""
    env = env or os.environ.get('FLASK_ENV', 'development')
    return config.get(env, DevelopmentConfig)
