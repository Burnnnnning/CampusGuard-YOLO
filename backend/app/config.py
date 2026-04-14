# -*- coding: utf-8 -*-
"""
应用配置文件 - 集中管理所有配置参数
单摄像头模式配置
"""
import os
import torch

basedir = os.path.abspath(os.path.dirname(__file__))


class Config:
    """全局配置类 - 单摄像头模式配置"""

    SECRET_KEY = os.environ.get('SECRET_KEY') or 'yolo-detection-secret-key-change-in-production'
    DEBUG = False

    MYSQL_USER = os.environ.get('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', '200401')
    MYSQL_HOST = os.environ.get('MYSQL_HOST', 'localhost')
    MYSQL_PORT = os.environ.get('MYSQL_PORT', '3306')
    MYSQL_DATABASE = os.environ.get('MYSQL_DATABASE', 'yolo_detection')

    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}?charset=utf8mb4"

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_size': 5,
        'pool_recycle': 3600,
        'pool_pre_ping': True
    }

    MODEL_PATH = os.path.join(basedir, '..', 'models', 'best.pt')
    CONFIDENCE_THRESHOLD = 0.45
    CROWD_CONFIDENCE_THRESHOLD = 0.55
    FALL_DOWN_CONFIDENCE_THRESHOLD = 0.65

    USE_GPU = torch.cuda.is_available()
    DEVICE = 'cuda:0' if USE_GPU else 'cpu'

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
    STREAM_FRAME_RATE = 30

    DEFAULT_VIDEO_SOURCE = os.path.join(basedir, '..', 'videos', 'video01.mp4')
    DEFAULT_CAMERA_LOCATION = '默认摄像头'

    CORS_ORIGINS = os.environ.get('CORS_ORIGINS', '*')
    JSON_AS_ASCII = False
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024

    # 人群聚集检测配置
    CROWD_DETECTION_ENABLED = True
    CROWD_EPS = 100  # DBSCAN邻域半径（像素）- 增大以更好检测重叠人群
    CROWD_MIN_SAMPLES = 5  # 最少聚集人数
    CROWD_DURATION_THRESHOLD = 3.0  # 持续时间阈值（秒）
    CROWD_COOLDOWN = 5.0  # 报警冷却时间（秒）
    CROWD_X_MARGIN = 50  # 水平边距 - 增大以覆盖相互遮挡的人群
    CROWD_Y_PADDING_RATIO = 0.6  # Y轴上边距比例（相对于人员高度）
    CROWD_BOTTOM_MARGIN = 30  # 底部边距

    # 摔倒延迟告警配置
    FALL_DOWN_DELAY_ENABLED = True  # 是否启用摔倒延迟告警
    FALL_DOWN_DELAY_THRESHOLD = 3.0  # 摔倒状态持续时间阈值（秒）- 建议设置2-5秒
    FALL_DOWN_COOLDOWN = 5.0  # 摔倒报警冷却时间（秒）
    FALL_DOWN_IOU_THRESHOLD = 0.3  # 摔倒位置匹配IoU阈值

    # 视频流性能优化配置
    VIDEO_RESOLUTION_SCALE = 1.0  # 分辨率缩放因子 (0.7=70%, 1.0=原尺寸)
