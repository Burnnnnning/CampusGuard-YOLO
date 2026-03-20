"""
数据模型 - SQLAlchemy ORM 模型定义

该模块定义了应用程序的数据模型，使用SQLAlchemy ORM进行数据库操作。
包含以下数据模型：
1. Camera - 单摄像头信息表
2. Event - 异常事件表
"""
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class Camera(db.Model):
    """
    单摄像头信息表模型
    系统仅支持单个摄像头，存储摄像头的基本信息
    """
    __tablename__ = 'camera'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    camera_id = db.Column(db.Integer, default=1)
    rtsp_url = db.Column(db.String(512), nullable=False)
    location = db.Column(db.String(255))
    status = db.Column(db.String(20), default='stopped')
    source_type = db.Column(db.String(20), default='file')

    @staticmethod
    def get_single_camera():
        """获取唯一的摄像头记录"""
        camera = Camera.query.first()
        if not camera:
            camera = Camera(
                camera_id=1,
                rtsp_url='d:/Desktop/GraduationProjectCode/backend/videos/video01.mp4',
                location='默认摄像头',
                status='stopped',
                source_type='file'
            )
            db.session.add(camera)
            db.session.commit()
        return camera


class Event(db.Model):
    """
    异常事件表模型
    存储所有检测到的异常事件信息
    """
    __tablename__ = 'events'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    camera_id = db.Column(db.Integer, default=1)
    anomaly_type = db.Column(db.String(50), nullable=False)
    confidence = db.Column(db.Float)
    screenshot_path = db.Column(db.String(512))
    created_at = db.Column(db.DateTime, default=datetime.now, index=True)
