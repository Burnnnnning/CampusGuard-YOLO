"""
事件服务 - 异常事件业务逻辑（多摄像头模式）
"""
import os
import cv2
import numpy as np
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import logging
from PIL import Image, ImageDraw, ImageFont

from app.models import Event, Camera, db
from app.config import Config

logger = logging.getLogger(__name__)

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class EventService:
    """异常事件服务 - 处理事件的创建、查询、归档和回放"""

    def __init__(self):
        """初始化事件服务"""
        self.screenshot_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'screenshots', 'events')
        os.makedirs(self.screenshot_dir, exist_ok=True)
        self.alert_callbacks = []
        self.font = None
        self._load_font()
    
    def _load_font(self):
        """加载中文字体"""
        font_paths = [
            'C:/Windows/Fonts/simhei.ttf',
            'C:/Windows/Fonts/msyh.ttc',
            'C:/Windows/Fonts/simsun.ttc',
            '/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf',
            '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
            '/System/Library/Fonts/PingFang.ttc',
        ]
        
        for font_path in font_paths:
            if os.path.exists(font_path):
                try:
                    self.font = ImageFont.truetype(font_path, 20)
                    logger.info(f"中文字体加载成功: {font_path}")
                    return
                except Exception as e:
                    logger.warning(f"加载字体失败 {font_path}: {e}")
        
        try:
            self.font = ImageFont.load_default()
            logger.warning("使用默认字体，中文可能无法正常显示")
        except Exception as e:
            logger.error(f"加载默认字体失败: {e}")
            self.font = None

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
            screenshot_path = self._save_screenshot(frame, detection)

            event = Event(
                camera_id=camera_id,
                anomaly_type=detection['class_name_cn'],
                confidence=detection['confidence'],
                screenshot_path=screenshot_path,
                created_at=datetime.now()
            )

            db.session.add(event)
            db.session.commit()

            logger.info(f"创建异常事件: camera_id={camera_id}, type={event.anomaly_type}, confidence={event.confidence:.2f}")

            self._trigger_alert(event, location)

            return event

        except Exception as e:
            db.session.rollback()
            logger.error(f"创建事件失败: {e}")
            return None

    def _save_screenshot(self, frame: np.ndarray, detection: Dict) -> str:
        """
        保存事件截图

        Args:
            frame: 图像帧
            detection: 检测结果

        Returns:
            截图相对路径（相对于backend目录）
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"event_{timestamp}.jpg"
        filepath = os.path.join(self.screenshot_dir, filename)

        annotated_frame = self._draw_detection_box(frame, detection)
        cv2.imwrite(filepath, annotated_frame)

        relative_path = os.path.join('screenshots', 'events', filename)
        return relative_path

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

        cv2.rectangle(annotated,
                    (bbox[0], bbox[1]),
                    (bbox[2], bbox[3]),
                    (0, 0, 255), 2)

        if detection.get('class_name') == 'crowd_gathering':
            crowd_count = detection.get('crowd_count', 0)
            label = f"{detection['class_name_cn']}: {crowd_count}人"
        else:
            label = f"{detection['class_name_cn']}: {detection['confidence']:.2f}"

        if self.font is not None:
            pil_image = Image.fromarray(cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB))
            draw = ImageDraw.Draw(pil_image)
            text_position = (bbox[0], max(0, bbox[1] - 25))
            draw.text(text_position, label, font=self.font, fill=(255, 0, 0))
            annotated = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
        else:
            cv2.putText(annotated, label,
                       (bbox[0], bbox[1] - 10),
                       cv2.FONT_HERSHEY_SIMPLEX,
                       0.5, (0, 0, 255), 2)

        return annotated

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

        camera = Camera.get_camera_by_id(event.camera_id)

        return {
            'id': event.id,
            'camera_id': event.camera_id,
            'camera_name': camera.name if camera else '未知摄像头',
            'camera_location': camera.location if camera else '',
            'camera_status': camera.status if camera else 'deleted',
            'anomaly_type': event.anomaly_type,
            'confidence': event.confidence,
            'screenshot_path': event.screenshot_path,
            'status': event.status or 'pending',
            'created_at': event.created_at.isoformat()
        }

    def search_events(self, **kwargs) -> Dict:
        """
        多维度查询异常事件

        Args:
            camera_id: 摄像头ID（可选）
            anomaly_type: 异常类型（可选）
            start_time: 开始时间（可选）
            end_time: 结束时间（可选）
            status: 事件状态（可选，pending/processed）
            page: 页码（默认1）
            page_size: 每页数量（默认20）

        Returns:
            分页查询结果（包含统计信息）
        """
        camera_id = kwargs.get('camera_id')
        anomaly_type = kwargs.get('anomaly_type')
        start_time = kwargs.get('start_time')
        end_time = kwargs.get('end_time')
        status = kwargs.get('status')
        page = int(kwargs.get('page', 1))
        page_size = int(kwargs.get('page_size', 20))

        query = Event.query

        if camera_id:
            query = query.filter(Event.camera_id == camera_id)

        if anomaly_type:
            query = query.filter(Event.anomaly_type == anomaly_type)

        if start_time:
            if isinstance(start_time, str):
                start_time = datetime.fromisoformat(start_time)
            query = query.filter(Event.created_at >= start_time)

        if end_time:
            if isinstance(end_time, str):
                end_time = datetime.fromisoformat(end_time)
            query = query.filter(Event.created_at <= end_time)

        if status:
            query = query.filter(Event.status == status)

        fall_count = query.filter(Event.anomaly_type == '摔倒').count()
        gather_count = query.filter(Event.anomaly_type == '人群聚集').count()
        pending_count = query.filter(Event.status == 'pending').count()
        processed_count = query.filter(Event.status == 'processed').count()

        avg_confidence_result = db.session.query(
            db.func.avg(Event.confidence)
        ).select_from(Event)
        if camera_id:
            avg_confidence_result = avg_confidence_result.filter(Event.camera_id == camera_id)
        if anomaly_type:
            avg_confidence_result = avg_confidence_result.filter(Event.anomaly_type == anomaly_type)
        if start_time:
            avg_confidence_result = avg_confidence_result.filter(Event.created_at >= start_time)
        if end_time:
            avg_confidence_result = avg_confidence_result.filter(Event.created_at <= end_time)
        if status:
            avg_confidence_result = avg_confidence_result.filter(Event.status == status)
        avg_confidence = avg_confidence_result.scalar() or 0

        query = query.order_by(Event.created_at.desc())

        pagination = query.paginate(page=page, per_page=page_size, error_out=False)

        cameras = {c.id: c for c in Camera.get_all_cameras_include_deleted()}
        events = []
        for event in pagination.items:
            camera = cameras.get(event.camera_id)
            events.append({
                'id': event.id,
                'camera_id': event.camera_id,
                'camera_name': camera.name if camera else '未知摄像头',
                'camera_location': camera.location if camera else '',
                'camera_status': camera.status if camera else 'deleted',
                'anomaly_type': event.anomaly_type,
                'confidence': event.confidence,
                'screenshot_path': event.screenshot_path,
                'status': event.status or 'pending',
                'created_at': event.created_at.isoformat()
            })

        return {
            'events': events,
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'total_pages': pagination.pages,
            'stats': {
                'fall_count': fall_count,
                'gather_count': gather_count,
                'pending_count': pending_count,
                'processed_count': processed_count,
                'avg_confidence': round(avg_confidence, 4) if avg_confidence else 0
            }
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

        cameras = {c.id: c for c in Camera.get_all_cameras_include_deleted()}
        result = []
        for event in events:
            camera = cameras.get(event.camera_id)
            result.append({
                'id': event.id,
                'camera_id': event.camera_id,
                'camera_name': camera.name if camera else '未知摄像头',
                'camera_location': camera.location if camera else '',
                'camera_status': camera.status if camera else 'deleted',
                'anomaly_type': event.anomaly_type,
                'confidence': event.confidence,
                'screenshot_path': event.screenshot_path,
                'status': event.status or 'pending',
                'created_at': event.created_at.isoformat()
            })

        return result

    def update_event_status(self, event_id: int, status: str) -> bool:
        """
        更新事件状态

        Args:
            event_id: 事件ID
            status: 新状态（pending/processed）

        Returns:
            是否成功更新
        """
        if status not in ['pending', 'processed']:
            logger.warning(f"无效的事件状态: {status}")
            return False

        try:
            event = Event.query.get(event_id)
            if not event:
                logger.warning(f"事件 {event_id} 不存在")
                return False

            event.status = status
            db.session.commit()

            logger.info(f"事件 {event_id} 状态已更新为: {status}")
            return True

        except Exception as e:
            db.session.rollback()
            logger.error(f"更新事件状态失败: {e}")
            return False

    def get_event_statistics(self, days: int = 7) -> Dict:
        """
        获取事件统计信息

        Args:
            days: 统计天数

        Returns:
            统计数据
        """
        start_date = datetime.now() - timedelta(days=days)

        total_count = Event.query.filter(Event.created_at >= start_date).count()

        type_stats = db.session.query(
            Event.anomaly_type,
            db.func.count(Event.id).label('count')
        ).filter(Event.created_at >= start_date).group_by(Event.anomaly_type).all()

        date_stats = db.session.query(
            db.func.date(Event.created_at).label('date'),
            db.func.count(Event.id).label('count')
        ).filter(Event.created_at >= start_date).group_by(
            db.func.date(Event.created_at)
        ).order_by(db.func.date(Event.created_at)).all()

        return {
            'total_count': total_count,
            'by_type': [{'type': t[0], 'count': t[1]} for t in type_stats],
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

            if event.screenshot_path:
                absolute_path = os.path.join(BACKEND_DIR, event.screenshot_path)
                if os.path.exists(absolute_path):
                    try:
                        os.remove(absolute_path)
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

        recent_count = Event.query.filter(Event.created_at >= start_time).count()

        type_counts = db.session.query(
            Event.anomaly_type,
            db.func.count(Event.id).label('count')
        ).filter(Event.created_at >= start_time).group_by(Event.anomaly_type).all()

        return {
            'recent_count': recent_count,
            'hours': hours,
            'by_type': [{'type': t[0], 'count': t[1]} for t in type_counts]
        }


event_service = EventService()
