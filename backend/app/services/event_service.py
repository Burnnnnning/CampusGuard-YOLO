"""
事件服务 - 异常事件业务逻辑
"""
import os
import cv2
import numpy as np
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from sqlalchemy import or_, and_
import logging
import json

from app.models import Event, Camera, db
from app.config import Config
from app.utils.response_util import make_response_data

logger = logging.getLogger(__name__)


class EventService:
    """异常事件服务 - 处理事件的创建、查询、归档和回放"""

    def __init__(self):
        """初始化事件服务"""
        # 视频片段保存目录
        self.video_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'videos', 'events')
        # 截图保存目录
        self.screenshot_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'screenshots', 'events')

        # 创建目录
        os.makedirs(self.video_dir, exist_ok=True)
        os.makedirs(self.screenshot_dir, exist_ok=True)

        # 消息推送回调函数
        self.alert_callbacks = []

    def create_event(self, camera_id: int, frame: np.ndarray, detection: Dict, location: str = "") -> Event:
        """
        创建异常事件记录

        Args:
            camera_id: 摄像头ID
            frame: 图像帧
            detection: 检测结果
            location: 位置描述

        Returns:
            创建的事件对象
        """
        try:
            # 保存截图
            screenshot_path = self._save_screenshot(camera_id, frame, detection)

            # 创建事件记录
            event = Event(
                camera_id=camera_id,
                anomaly_type=detection['class_name_cn'],
                confidence=detection['confidence'],
                screenshot_path=screenshot_path,
                created_at=datetime.now()
            )

            db.session.add(event)
            db.session.commit()

            logger.info(f"创建异常事件: camera_id={camera_id}, type={event.anomaly_type}")

            # 触发报警和消息推送
            self._trigger_alert(event, location)

            # 截取视频片段（异步处理）
            self._save_video_segment(camera_id, event.id)

            return event

        except Exception as e:
            db.session.rollback()
            logger.error(f"创建事件失败: {e}")
            return None

    def _save_screenshot(self, camera_id: int, frame: np.ndarray, detection: Dict) -> str:
        """
        保存事件截图

        Args:
            camera_id: 摄像头ID
            frame: 图像帧
            detection: 检测结果

        Returns:
            截图文件路径
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"event_{camera_id}_{timestamp}.jpg"
        filepath = os.path.join(self.screenshot_dir, filename)

        # 绘制检测框
        annotated_frame = self._draw_detection_box(frame, detection)

        # 保存截图
        cv2.imwrite(filepath, annotated_frame)

        return filepath

    def _draw_detection_box(self, frame: np.ndarray, detection: Dict) -> np.ndarray:
        """
        在图像上绘制检测框

        Args:
            frame: 原始图像
            detection: 检测结果

        Returns:
            绘制了检测框的图像
        """
        annotated = frame.copy()
        bbox = detection['bbox']

        # 绘制红色检测框
        cv2.rectangle(annotated,
                    (bbox[0], bbox[1]),
                    (bbox[2], bbox[3]),
                    (0, 0, 255), 2)

        # 绘制标签
        label = f"{detection['class_name_cn']}: {detection['confidence']:.2f}"
        cv2.putText(annotated, label,
                   (bbox[0], bbox[1] - 10),
                   cv2.FONT_HERSHEY_SIMPLEX,
                   0.5, (0, 0, 255), 2)

        return annotated

    def _save_video_segment(self, camera_id: int, event_id: int):
        """
        异步保存视频片段
        发生异常事件时，截取前后几秒的视频片段

        Args:
            camera_id: 摄像头ID
            event_id: 事件ID
        """
        # 这里简化处理，实际实现需要缓冲视频流
        # 可以使用队列保存最近N秒的帧，事件触发时保存
        pass

    def _trigger_alert(self, event: Event, location: str):
        """
        触发报警和消息推送

        Args:
            event: 事件对象
            location: 位置描述
        """
        alert_data = {
            'event_id': event.id,
            'camera_id': event.camera_id,
            'anomaly_type': event.anomaly_type,
            'confidence': event.confidence,
            'created_at': event.created_at.isoformat(),
            'location': location,
            'screenshot_path': event.screenshot_path
        }

        # 调用所有注册的回调函数
        for callback in self.alert_callbacks:
            try:
                callback(alert_data)
            except Exception as e:
                logger.error(f"消息推送回调失败: {e}")

        logger.info(f"触发报警: {alert_data}")

    def register_alert_callback(self, callback):
        """
        注册报警回调函数

        Args:
            callback: 回调函数，接收报警数据
        """
        self.alert_callbacks.append(callback)
        logger.info("报警回调函数已注册")

    def get_event(self, event_id: int) -> Optional[Dict]:
        """
        获取指定事件的详细信息

        Args:
            event_id: 事件ID

        Returns:
            事件信息
        """
        event = Event.query.get(event_id)
        if not event:
            return None

        # 获取摄像头信息
        camera = Camera.query.filter_by(camera_id=event.camera_id).first()

        return {
            'id': event.id,
            'camera_id': event.camera_id,
            'camera_location': camera.location if camera else '',
            'anomaly_type': event.anomaly_type,
            'confidence': event.confidence,
            'screenshot_path': event.screenshot_path,
            'created_at': event.created_at.isoformat()
        }

    def search_events(self, **kwargs) -> Dict:
        """
        多维度查询异常事件
        支持按时间、地点、事件类型等条件查询

        Args:
            camera_id: 摄像头ID（可选）
            anomaly_type: 异常类型（可选）
            start_time: 开始时间（可选）
            end_time: 结束时间（可选）
            page: 页码（默认1）
            page_size: 每页数量（默认20）

        Returns:
            分页查询结果
        """
        # 解析参数
        camera_id = kwargs.get('camera_id')
        anomaly_type = kwargs.get('anomaly_type')
        start_time = kwargs.get('start_time')
        end_time = kwargs.get('end_time')
        page = int(kwargs.get('page', 1))
        page_size = int(kwargs.get('page_size', 20))

        # 构建查询
        query = Event.query

        # 按摄像头ID过滤
        if camera_id is not None:
            query = query.filter(Event.camera_id == camera_id)

        # 按异常类型过滤
        if anomaly_type:
            query = query.filter(Event.anomaly_type == anomaly_type)

        # 按时间范围过滤
        if start_time:
            if isinstance(start_time, str):
                start_time = datetime.fromisoformat(start_time)
            query = query.filter(Event.created_at >= start_time)

        if end_time:
            if isinstance(end_time, str):
                end_time = datetime.fromisoformat(end_time)
            query = query.filter(Event.created_at <= end_time)

        # 按时间倒序排列
        query = query.order_by(Event.created_at.desc())

        # 分页
        pagination = query.paginate(page=page, per_page=page_size, error_out=False)

        # 构建结果
        events = []
        for event in pagination.items:
            camera = Camera.query.filter_by(camera_id=event.camera_id).first()
            events.append({
                'id': event.id,
                'camera_id': event.camera_id,
                'camera_location': camera.location if camera else '',
                'anomaly_type': event.anomaly_type,
                'confidence': event.confidence,
                'screenshot_path': event.screenshot_path,
                'created_at': event.created_at.isoformat()
            })

        return {
            'events': events,
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'total_pages': pagination.pages
        }

    def get_recent_events(self, limit: int = 10) -> List[Dict]:
        """
        获取最近的异常事件

        Args:
            limit: 返回数量限制

        Returns:
            最近的事件列表
        """
        events = Event.query.order_by(Event.created_at.desc()).limit(limit).all()

        result = []
        for event in events:
            camera = Camera.query.filter_by(camera_id=event.camera_id).first()
            result.append({
                'id': event.id,
                'camera_id': event.camera_id,
                'camera_location': camera.location if camera else '',
                'anomaly_type': event.anomaly_type,
                'confidence': event.confidence,
                'screenshot_path': event.screenshot_path,
                'created_at': event.created_at.isoformat()
            })

        return result

    def get_event_statistics(self, days: int = 7) -> Dict:
        """
        获取事件统计信息

        Args:
            days: 统计天数

        Returns:
            统计数据
        """
        start_date = datetime.now() - timedelta(days=days)

        # 总事件数
        total_count = Event.query.filter(Event.created_at >= start_date).count()

        # 按类型分组统计
        type_stats = db.session.query(
            Event.anomaly_type,
            db.func.count(Event.id).label('count')
        ).filter(Event.created_at >= start_date).group_by(Event.anomaly_type).all()

        # 按摄像头分组统计
        camera_stats = db.session.query(
            Event.camera_id,
            db.func.count(Event.id).label('count')
        ).filter(Event.created_at >= start_date).group_by(Event.camera_id).all()

        # 按日期分组统计
        date_stats = db.session.query(
            db.func.date(Event.created_at).label('date'),
            db.func.count(Event.id).label('count')
        ).filter(Event.created_at >= start_date).group_by(
            db.func.date(Event.created_at)
        ).order_by(db.func.date(Event.created_at)).all()

        return {
            'total_count': total_count,
            'by_type': [{'type': t[0], 'count': t[1]} for t in type_stats],
            'by_camera': [{'camera_id': c[0], 'count': c[1]} for c in camera_stats],
            'by_date': [{'date': d[0].isoformat(), 'count': d[1]} for d in date_stats],
            'days': days
        }

    def delete_event(self, event_id: int) -> bool:
        """
        删除指定事件

        Args:
            event_id: 事件ID

        Returns:
            是否成功删除
        """
        try:
            event = Event.query.get(event_id)
            if not event:
                logger.warning(f"事件 {event_id} 不存在")
                return False

            # 删除截图文件
            if event.screenshot_path and os.path.exists(event.screenshot_path):
                try:
                    os.remove(event.screenshot_path)
                except Exception as e:
                    logger.error(f"删除截图文件失败: {e}")

            db.session.delete(event)
            db.session.commit()

            logger.info(f"事件 {event_id} 已删除")
            return True

        except Exception as e:
            db.session.rollback()
            logger.error(f"删除事件失败: {e}")
            return False

    def get_event_types(self) -> List[str]:
        """
        获取所有事件类型

        Returns:
            事件类型列表
        """
        types = db.session.query(Event.anomaly_type).distinct().all()
        return [t[0] for t in types]

    def get_alerts_summary(self, hours: int = 24) -> Dict:
        """
        获取警报摘要

        Args:
            hours: 统计小时数

        Returns:
            警报摘要
        """
        start_time = datetime.now() - timedelta(hours=hours)

        # 最近N小时的警报数量
        recent_count = Event.query.filter(Event.created_at >= start_time).count()

        # 按类型统计
        type_counts = db.session.query(
            Event.anomaly_type,
            db.func.count(Event.id).label('count')
        ).filter(Event.created_at >= start_time).group_by(Event.anomaly_type).all()

        # 按摄像头统计
        camera_counts = db.session.query(
            Event.camera_id,
            db.func.count(Event.id).label('count')
        ).filter(Event.created_at >= start_time).group_by(Event.camera_id).all()

        return {
            'recent_count': recent_count,
            'hours': hours,
            'by_type': [{'type': t[0], 'count': t[1]} for t in type_counts],
            'by_camera': [{'camera_id': c[0], 'count': c[1]} for c in camera_counts]
        }


# 全局事件服务实例
event_service = EventService()
