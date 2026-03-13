"""
数据模型 - SQLAlchemy ORM 模型定义
"""
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class Camera(db.Model):
    """摄像头模型"""
    __tablename__ = 'cameras'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    camera_id = db.Column(db.Integer, unique=True, nullable=False, index=True)
    rtsp_url = db.Column(db.String(512), nullable=False)
    location = db.Column(db.String(255), nullable=True)
    status = db.Column(db.String(20), default='stopped')  # running, stopped, error
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    # 关系
    events = db.relationship('Event', backref='camera', lazy=True, cascade='all, delete-orphan')


class Event(db.Model):
    """异常事件模型"""
    __tablename__ = 'events'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    camera_id = db.Column(db.Integer, db.ForeignKey('cameras.camera_id'), nullable=False, index=True)
    anomaly_type = db.Column(db.String(50), nullable=False, index=True)
    confidence = db.Column(db.Float, nullable=True)
    location = db.Column(db.String(255), nullable=True)
    screenshot_path = db.Column(db.String(512), nullable=True)
    video_clip_path = db.Column(db.String(512), nullable=True)
    handled = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False, index=True)

    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'camera_id': self.camera_id,
            'anomaly_type': self.anomaly_type,
            'confidence': float(self.confidence) if self.confidence else None,
            'location': self.location,
            'screenshot_path': self.screenshot_path,
            'video_clip_path': self.video_clip_path,
            'handled': self.handled,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class SystemConfig(db.Model):
    """系统配置模型"""
    __tablename__ = 'system_config'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    config_key = db.Column(db.String(100), unique=True, nullable=False, index=True)
    config_value = db.Column(db.Text, nullable=True)
    description = db.Column(db.String(255), nullable=True)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
