# -*- coding: utf-8 -*-
"""
数据模型定义模块（SQLAlchemy ORM）

定义应用程序的数据库表结构，通过 SQLAlchemy ORM 映射到 MySQL。
包含以下数据模型：
- Camera：摄像头信息表，支持多摄像头管理
- Event：异常事件表，记录所有检测到的异常行为
"""
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

# SQLAlchemy 数据库实例，由 __init__.py 中的 create_app() 绑定到 Flask 应用
db = SQLAlchemy()

# Camera 继承 db.Model，定义数据库表结构和操作
class Camera(db.Model):
    """
    摄像头信息表模型
    存储每个摄像头的配置信息，支持 RTSP 网络摄像头和本地视频流两种视频源。
    与 Event 表为一对多关系：一个摄像头可产生多个事件。
    """
    __tablename__ = 'camera'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)         # 自增主键
    name = db.Column(db.String(100), nullable=False)                         # 摄像头名称，不可为空
    url = db.Column(db.String(512), nullable=False)                          # 视频源地址（RTSP流或本地文件路径），不可为空
    location = db.Column(db.String(255))                                     # 摄像头安装位置描述
    status = db.Column(db.String(20), default='stopped')                     # 运行状态：running（运行中）/ stopped（已停止）/ deleted（软删除）
    source_type = db.Column(db.String(20), default='file')                   # 视频源类型：rtsp（网络串流）/ file（本地文件）

    def to_dict(self):
        """
        将摄像头对象转换为字典

        Returns:
            dict: 包含所有字段的字典，用于 JSON 序列化返回前端
        """
        return {
            'id': self.id,
            'name': self.name,
            'url': self.url,
            'location': self.location,
            'status': self.status,
            'source_type': self.source_type
        }

    # 静态方法，用于数据库操作
    # 不需要实例化对象self即可调用，直接通过类名调用
    # 获取数据库中所有未被软删除的摄像头记录
    @staticmethod
    def get_all_cameras():
        return Camera.query.filter(Camera.status != 'deleted').all()

    # 获取所有摄像头（包括已删除的），用于管理后台
    @staticmethod
    def get_all_cameras_include_deleted():
        return Camera.query.all()

    @staticmethod
    def get_camera_by_id(camera_id):
        """
        根据主键 ID 获取单个摄像头

        Args:
            camera_id: 摄像头的自增 ID

        Returns:
            Camera | None: 找到的摄像头对象，不存在则返回 None
        """
        return Camera.query.get(camera_id)

    @staticmethod
    def create_camera(name, url, location='', source_type='file'):
        """
        创建并保存一个新的摄像头记录

        Args:
            name: 摄像头名称
            url: 视频源地址（RTSP 流或本地文件路径）
            location: 摄像头位置描述，可为空字符串
            source_type: 视频源类型，默认 'file'

        Returns:
            Camera: 新建的摄像头对象（已提交到数据库）
        """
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

    存储所有 YOLO 检测到的异常行为事件，包括摔倒和人群聚集。
    每个事件关联一个摄像头，通过 created_at 支持按时间检索。
    综合监控界面通过查询此表获取历史告警记录。
    """
    __tablename__ = 'events'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)         # 自增主键
    camera_id = db.Column(db.Integer, default=1)                             # 关联的摄像头 ID，默认值为 1
    anomaly_type = db.Column(db.String(50), nullable=False)                  # 异常类型：fall down（摔倒）/ crowd_gathering（人群聚集）
    confidence = db.Column(db.Float)                                         # 检测置信度（0.0~1.0）
    screenshot_path = db.Column(db.String(512))                              # 事件截图文件的存储路径
    status = db.Column(db.String(20), default='pending')                     # 事件处理状态：pending（待处理）/ processed（已处理）
    created_at = db.Column(db.DateTime, default=datetime.now, index=True)    # 事件创建时间，已建立索引以加速时间范围查询
