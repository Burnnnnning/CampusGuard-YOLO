# -*- coding: utf-8 -*-
"""
应用配置文件 - 集中管理所有配置参数
多摄像头模式配置
"""
import os
import torch

# 获取当前文件所在目录的绝对路径，用于构建其他路径的基路径
basedir = os.path.abspath(os.path.dirname(__file__))


class Config:
    """全局配置类"""

    # ==================== Flask 核心配置 ====================
    # Flask密钥，可通过环境变量覆盖
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'yolo-detection-secret-key-change-in-production'
    # 调试模式开关，生产环境设为False
    DEBUG = False

    # ==================== MySQL 数据库连接配置 ====================
    # os.environ是一个字典对象，存储所有系统环境变量
    # os.environ.get('KEY', '默认值')获取环境变量KEY的值，若KEY不存在则返回默认值
    # .get() — 字典的安全取值方法，类似于字典的[]操作符，但不会抛出异常
    # 例如：os.environ.get('KEY', '默认值') 会返回environ['KEY']的值，若KEY不存在则返回默认值
    # 数据库用户名、密码、主机地址、端口、名称
    MYSQL_USER = os.environ.get('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', '200401')
    MYSQL_HOST = os.environ.get('MYSQL_HOST', 'localhost')
    MYSQL_PORT = os.environ.get('MYSQL_PORT', '3306')
    MYSQL_DATABASE = os.environ.get('MYSQL_DATABASE', 'yolo_detection')

    # SQLAlchemy连接字符串
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}?charset=utf8mb4"  
    
    # 关闭对象修改追踪，节省内存
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # 数据库连接池配置
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_size': 5,        # 连接池大小
        'pool_recycle': 3600,  # 连接回收时间（秒），1小时
        'pool_pre_ping': True  # 每次使用前检测连接是否有效
    }

    # ==================== YOLO 模型配置 ====================
    # YOLO模型权重文件路径，使用os.path.join()拼接路径
    MODEL_PATH = os.path.join(basedir, '..', 'models', 'best_YOLO11n.pt')
    # 通用检测置信度阈值（站立人员等）
    CONFIDENCE_THRESHOLD = 0.45
    # 人群聚集检测置信度阈值
    CROWD_CONFIDENCE_THRESHOLD = 0.55
    # 摔倒检测置信度阈值
    FALL_DOWN_CONFIDENCE_THRESHOLD = 0.65

    # 自动检测CUDA可用性，优先使用GPU加速
    USE_GPU = torch.cuda.is_available()
    DEVICE = 'cuda:0' if USE_GPU else 'cpu'

    # 摔倒 / 站立人员 YOLO 模型直接输出类别
    # 人群聚集 DBSCAN 聚类算法计算
    # 模型输出所有类别映射（英文 -> 中文）
    MODEL_CLASSES = {  
        'fall down': '摔倒',
        'stand person': '站立人员'
    }
    # 异常行为类别（会触发告警的类别）
    ANOMALY_CLASSES = {  
        'fall down': '摔倒'
    }
    # 正常行为类别（不触发告警）
    NORMAL_CLASSES = {  
        'stand person': '站立人员'
    }

    # ==================== 视频流配置 ====================
    # RTSP流连接超时时间（秒）
    RTSP_TIMEOUT = 10
    # 视频流帧率
    STREAM_FRAME_RATE = 30

    # 默认本地视频文件路径
    DEFAULT_VIDEO_SOURCE = os.path.join(basedir, '..', 'videos', 'video01.mp4')
    # 默认摄像头位置名称
    DEFAULT_CAMERA_LOCATION = '默认摄像头'
    
    # ==================== 跨域与请求配置 ====================
    # 允许跨域来源，*表示允许所有
    # 前后端不在同一域名/端口时，需要配置CORS
    CORS_ORIGINS = os.environ.get('CORS_ORIGINS', '*')
    # 请求体最大大小（16MB）
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024

    # 人群聚集检测配置
    # 是否启用人群聚集检测
    CROWD_DETECTION_ENABLED = True
    # DBSCAN邻域半径（像素）- 增大以更好检测重叠人群
    CROWD_EPS = 100
    # 最少聚集人数
    CROWD_MIN_SAMPLES = 5
    # 持续时间阈值（秒）
    CROWD_DURATION_THRESHOLD = 3.0
    # 报警冷却时间（秒）
    CROWD_COOLDOWN = 5.0
    # 水平边距 - 增大以覆盖相互遮挡的人群
    CROWD_X_MARGIN = 50
    # Y轴上边距比例（相对于人员高度）
    CROWD_Y_PADDING_RATIO = 0.6
    # 底部边距
    CROWD_BOTTOM_MARGIN = 30

    # 人员摔倒延迟检测配置
    # 是否启用摔倒延迟告警
    FALL_DOWN_DELAY_ENABLED = True
    # 摔倒状态持续时间阈值（秒）- 建议设置2-5秒
    FALL_DOWN_DELAY_THRESHOLD = 3.0
    # 摔倒报警冷却时间（秒）
    FALL_DOWN_COOLDOWN = 5.0
    # 摔倒位置匹配IoU阈值
    FALL_DOWN_IOU_THRESHOLD = 0.3

    # 视频流性能优化配置
    # 分辨率缩放因子 (0.7=70%, 1.0=原尺寸)
    VIDEO_RESOLUTION_SCALE = 1.0
