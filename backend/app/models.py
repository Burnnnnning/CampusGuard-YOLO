"""
数据模型 - SQLAlchemy ORM 模型定义
与 database/init.sql 表结构完全对应
"""
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class Camera(db.Model):
    """摄像头模型"""
    __tablename__ = 'cameras'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment='自增主键')
    camera_id = db.Column(db.Integer, unique=True, nullable=False, index=True, comment='摄像头ID')
    rtsp_url = db.Column(db.String(512), nullable=False, comment='RTSP视频流地址')
    location = db.Column(db.String(255), nullable=True, comment='摄像头位置')
    status = db.Column(db.String(20), default='stopped', index=True, comment='状态: running/stopped/error')
    created_at = db.Column(db.DateTime, default=datetime.now, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间')

    # 关系
    events = db.relationship('Event', backref='camera', lazy=True, cascade='all, delete-orphan')


class Event(db.Model):
    """异常事件模型"""
    __tablename__ = 'events'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment='自增主键')
    camera_id = db.Column(db.Integer, db.ForeignKey('cameras.camera_id', ondelete='CASCADE'), nullable=False, index=True, comment='摄像头ID')
    anomaly_type = db.Column(db.String(50), nullable=False, index=True, comment='异常类型: fall/crowd/fight/run')
    confidence = db.Column(db.Float, nullable=True, comment='置信度 0-1')
    location = db.Column(db.String(255), nullable=True, comment='位置')
    screenshot_path = db.Column(db.String(512), nullable=True, comment='截图路径')
    video_clip_path = db.Column(db.String(512), nullable=True, comment='视频片段路径')
    handled = db.Column(db.Boolean, default=False, nullable=False, index=True, comment='是否已处理: 0-未处理 1-已处理')
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False, index=True, comment='创建时间')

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

    id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment='自增主键')
    config_key = db.Column(db.String(100), unique=True, nullable=False, index=True, comment='配置键')
    config_value = db.Column(db.Text, nullable=True, comment='配置值')
    description = db.Column(db.String(255), nullable=True, comment='配置描述')
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间')


def init_system_config():
    """初始化系统配置数据"""
    default_configs = [
        {
            'config_key': 'confidence_threshold',
            'config_value': '0.5',
            'description': 'YOLO检测置信度阈值'
        },
        {
            'config_key': 'max_streams',
            'config_value': '5',
            'description': '最大并发视频流数量'
        },
        {
            'config_key': 'rtsp_timeout',
            'config_value': '10',
            'description': 'RTSP连接超时时间(秒)'
        },
        {
            'config_key': 'anomaly_classes',
            'config_value': '{"fall": "摔倒", "crowd": "人群聚集"}',
            'description': '异常行为分类'
        }
    ]
    
    for config_data in default_configs:
        existing = SystemConfig.query.filter_by(config_key=config_data['config_key']).first()
        if not existing:
            config = SystemConfig(**config_data)
            db.session.add(config)
    
    db.session.commit()
