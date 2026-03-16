"""
数据模型 - SQLAlchemy ORM 模型定义
"""
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


# 摄像头表
class Camera(db.Model):
    __tablename__ = 'cameras'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    camera_id = db.Column(db.Integer, unique=True, nullable=False, index=True)
    rtsp_url = db.Column(db.String(512), nullable=False)
    location = db.Column(db.String(255))
    status = db.Column(db.String(20), default='stopped')


# 异常事件表
class Event(db.Model):
    __tablename__ = 'events'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    camera_id = db.Column(db.Integer, db.ForeignKey('cameras.camera_id', ondelete='CASCADE'), nullable=False, index=True)
    anomaly_type = db.Column(db.String(50), nullable=False)
    confidence = db.Column(db.Float)
    screenshot_path = db.Column(db.String(512))
    created_at = db.Column(db.DateTime, default=datetime.now, index=True)
