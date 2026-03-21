"""
数据模型 - SQLAlchemy ORM 模型定义

该模块定义了应用程序的数据模型，使用SQLAlchemy ORM进行数据库操作。
包含以下数据模型：
1. Camera - 摄像头信息表（支持多摄像头）
2. Event - 异常事件表
"""
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class Camera(db.Model):
    """
    摄像头信息表模型
    支持多摄像头配置，存储摄像头的基本信息
    """
    __tablename__ = 'camera'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)
    url = db.Column(db.String(512), nullable=False)
    location = db.Column(db.String(255))
    status = db.Column(db.String(20), default='stopped')
    source_type = db.Column(db.String(20), default='file')

    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'name': self.name,
            'url': self.url,
            'location': self.location,
            'status': self.status,
            'source_type': self.source_type
        }

    @staticmethod
    def get_all_cameras():
        """获取所有摄像头"""
        return Camera.query.all()

    @staticmethod
    def get_camera_by_id(camera_id):
        """根据ID获取摄像头"""
        return Camera.query.get(camera_id)

    @staticmethod
    def create_camera(name, url, location='', source_type='file'):
        """创建新摄像头"""
        camera = Camera(
            name=name,
            url=url,
            location=location,
            status='stopped',
            source_type=source_type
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
    status = db.Column(db.String(20), default='pending')
    created_at = db.Column(db.DateTime, default=datetime.now, index=True)
