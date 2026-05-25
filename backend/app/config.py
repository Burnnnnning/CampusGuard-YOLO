# -*- coding: utf-8 -*-
"""
应用配置文件 - 集中管理所有配置参数
多摄像头模式配置
"""
import os
import torch

basedir = os.path.abspath(os.path.dirname(__file__))


class Config:
    """全局配置类"""

    # ==================== Flask 核心配置 ====================
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'yolo-detection-secret-key-change-in-production'  # Flask密钥，可通过环境变量覆盖
    DEBUG = False  # 调试模式开关，生产环境设为False

    # ==================== MySQL 数据库连接配置 ====================
    MYSQL_USER = os.environ.get('MYSQL_USER', 'root')  # 数据库用户名
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', '200401')  # 数据库密码
    MYSQL_HOST = os.environ.get('MYSQL_HOST', 'localhost')  # 数据库主机地址
    MYSQL_PORT = os.environ.get('MYSQL_PORT', '3306')  # 数据库端口
    MYSQL_DATABASE = os.environ.get('MYSQL_DATABASE', 'yolo_detection')  # 数据库名称

    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}?charset=utf8mb4"  # SQLAlchemy连接字符串

    SQLALCHEMY_TRACK_MODIFICATIONS = False  # 关闭对象修改追踪，节省内存

    SQLALCHEMY_ENGINE_OPTIONS = {  # 数据库连接池配置
        'pool_size': 5,  # 连接池大小
        'pool_recycle': 3600,  # 连接回收时间（秒），1小时
        'pool_pre_ping': True  # 每次使用前检测连接是否有效
    }

    # ==================== YOLO 模型配置 ====================
    MODEL_PATH = os.path.join(basedir, '..', 'models', 'best_YOLO11n.pt')  # YOLO模型权重文件路径
    CONFIDENCE_THRESHOLD = 0.45  # 通用检测置信度阈值（站立人员等）
    CROWD_CONFIDENCE_THRESHOLD = 0.55  # 人群聚集检测置信度阈值
    FALL_DOWN_CONFIDENCE_THRESHOLD = 0.65  # 摔倒检测置信度阈值

    USE_GPU = torch.cuda.is_available()  # 是否使用GPU加速，自动检测CUDA可用性
    DEVICE = 'cuda:0' if USE_GPU else 'cpu'  # 计算设备，优先使用GPU

    MODEL_CLASSES = {  # 模型输出所有类别映射（英文 -> 中文）
        'fall down': '摔倒',
        'stand person': '站立人员'
    }

    ANOMALY_CLASSES = {  # 异常行为类别（会触发告警的类别）
        'fall down': '摔倒'
    }

    NORMAL_CLASSES = {  # 正常行为类别（不触发告警）
        'stand person': '站立人员'
    }

    # ==================== 视频流配置 ====================
    RTSP_TIMEOUT = 10  # RTSP流连接超时时间（秒）
    STREAM_FRAME_RATE = 30  # 视频流帧率

    DEFAULT_VIDEO_SOURCE = os.path.join(basedir, '..', 'videos', 'video01.mp4')  # 默认本地视频文件路径
    DEFAULT_CAMERA_LOCATION = '默认摄像头'  # 默认摄像头位置名称

    # ==================== 跨域与请求配置 ====================
    CORS_ORIGINS = os.environ.get('CORS_ORIGINS', '*')  # 允许跨域来源，*表示允许所有
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 请求体最大大小（16MB）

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
