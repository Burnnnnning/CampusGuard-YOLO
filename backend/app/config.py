import os

basedir = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'yolo-detection-secret-key-change-in-production'
    DEBUG = False

    MYSQL_USER = os.environ.get('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', 'password')
    MYSQL_HOST = os.environ.get('MYSQL_HOST', 'localhost')
    MYSQL_PORT = os.environ.get('MYSQL_PORT', '3306')
    MYSQL_DATABASE = os.environ.get('MYSQL_DATABASE', 'yolo_detection')

    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}?charset=utf8mb4"

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_size': 10,
        'pool_recycle': 3600,
        'pool_pre_ping': True
    }

    MODEL_PATH = os.path.join(basedir, '..', 'models', 'best.pt')
    CONFIDENCE_THRESHOLD = 0.5

    MODEL_CLASSES = {
        'fall down': '摔倒',
        'stand person': '站立人员'
    }

    ANOMALY_CLASSES = {
        'fall down': '摔倒'
    }

    NORMAL_CLASSES = {
        'stand person': '站立人员'
    }

    RTSP_TIMEOUT = 10
    MAX_STREAMS = 5
    STREAM_FRAME_RATE = 30

    SCREENSHOT_DIR = os.path.join(basedir, '..', 'screenshots')
    LOG_DIR = os.path.join(basedir, '..', 'logs')

    CORS_ORIGINS = os.environ.get('CORS_ORIGINS', '*')

    JSON_AS_ASCII = False
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024

    os.makedirs(SCREENSHOT_DIR, exist_ok=True)
    os.makedirs(LOG_DIR, exist_ok=True)
