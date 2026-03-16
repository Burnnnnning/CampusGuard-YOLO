# -*- coding: utf-8 -*-
"""
应用配置文件 - 集中管理所有配置参数
"""
import os

basedir = os.path.abspath(os.path.dirname(__file__))


class Config:
    """全局配置类 - 所有应用配置的集合"""

    # Flask 基础配置
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'yolo-detection-secret-key-change-in-production'
    DEBUG = False

    # 数据库配置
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

    # YOLO 模型配置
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

    # 视频流配置
    RTSP_TIMEOUT = 10
    MAX_STREAMS = 5
    STREAM_FRAME_RATE = 30

    # Web 服务配置
    CORS_ORIGINS = os.environ.get('CORS_ORIGINS', '*')
    JSON_AS_ASCII = False
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
