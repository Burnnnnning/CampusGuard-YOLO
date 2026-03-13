"""
事件服务 - 异常事件业务逻辑
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy import and_, or_

from app.models import db, Event, Camera
from app.utils.db_database import DatabaseSession


class EventService:
    """事件服务类"""

    @staticmethod
    def save_event(
        camera_id: int,
        anomaly_type: str,
        confidence: float,
        location: str = None,
        screenshot_path: str = None
    ) -> Optional[int]:
        """
        保存异常事件

        Args:
            camera_id: 摄像头ID
            anomaly_type: 异常类型
            confidence: 置信度
            location: 位置
            screenshot_path: 截图路径

        Returns:
            事件ID
        """
        try:
            with DatabaseSession() as session:
                event = Event(
                    camera_id=camera_id,
                    anomaly_type=anomaly_type,
                    confidence=confidence,
                    location=location,
                    screenshot_path=screenshot_path,
                    handled=False,
                    created_at=datetime.now()
                )
                session.add(event)
                session.flush()
                event_id = event.id
                return event_id
        except Exception as e:
            print(f"[事件服务] 保存事件失败: {e}")
            return None

    @staticmethod
    def query_events(
        camera_id: Optional[int] = None,
        anomaly_type: Optional[str] = None,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        handled: Optional[bool] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict]:
        """
        查询异常事件

        Args:
            camera_id: 摄像头ID
            anomaly_type: 异常类型
            start_time: 开始时间
            end_time: 结束时间
            handled: 是否已处理
            limit: 返回数量限制
            offset: 偏移量

        Returns:
            事件列表
        """
        try:
            query = Event.query

            # 构建过滤条件
            conditions = []

            if camera_id is not None:
                conditions.append(Event.camera_id == camera_id)

            if anomaly_type is not None:
                conditions.append(Event.anomaly_type == anomaly_type)

            if handled is not None:
                conditions.append(Event.handled == handled)

            if start_time:
                try:
                    start_dt = datetime.fromisoformat(start_time)
                    conditions.append(Event.created_at >= start_dt)
                except ValueError:
                    pass

            if end_time:
                try:
                    end_dt = datetime.fromisoformat(end_time)
                    conditions.append(Event.created_at <= end_dt)
                except ValueError:
                    pass

            if conditions:
                query = query.filter(and_(*conditions))

            # 排序和分页
            events = query.order_by(Event.created_at.desc()).offset(offset).limit(limit).all()

            return [event.to_dict() for event in events]

        except Exception as e:
            print(f"[事件服务] 查询事件失败: {e}")
            return []

    @staticmethod
    def get_event(event_id: int) -> Optional[Dict]:
        """
        获取单个事件详情

        Args:
            event_id: 事件ID

        Returns:
            事件详情
        """
        try:
            event = Event.query.get(event_id)
            if event:
                return event.to_dict()
            return None
        except Exception as e:
            print(f"[事件服务] 获取事件失败: {e}")
            return None

    @staticmethod
    def mark_handled(event_id: int, handled: bool = True) -> bool:
        """
        标记事件为已处理/未处理

        Args:
            event_id: 事件ID
            handled: 是否已处理

        Returns:
            是否成功
        """
        try:
            with DatabaseSession() as session:
                event = session.query(Event).filter(Event.id == event_id).first()
                if event:
                    event.handled = handled
                    return True
                return False
        except Exception as e:
            print(f"[事件服务] 更新事件状态失败: {e}")
            return False

    @staticmethod
    def delete_event(event_id: int) -> bool:
        """
        删除事件

        Args:
            event_id: 事件ID

        Returns:
            是否成功
        """
        try:
            with DatabaseSession() as session:
                event = session.query(Event).filter(Event.id == event_id).first()
                if event:
                    session.delete(event)
                    return True
                return False
        except Exception as e:
            print(f"[事件服务] 删除事件失败: {e}")
            return False

    @staticmethod
    def get_statistics(camera_id: Optional[int] = None) -> Dict[str, Any]:
        """
        获取事件统计信息

        Args:
            camera_id: 摄像头ID（可选）

        Returns:
            统计信息
        """
        try:
            query = Event.query

            if camera_id is not None:
                query = query.filter(Event.camera_id == camera_id)

            total = query.count()
            handled = query.filter(Event.handled == True).count()
            unhandled = total - handled

            # 按异常类型统计
            type_stats = {}
            for event in query.all():
                anomaly_type = event.anomaly_type
                type_stats[anomaly_type] = type_stats.get(anomaly_type, 0) + 1

            return {
                'total': total,
                'handled': handled,
                'unhandled': unhandled,
                'by_type': type_stats
            }
        except Exception as e:
            print(f"[事件服务] 获取统计信息失败: {e}")
            return {
                'total': 0,
                'handled': 0,
                'unhandled': 0,
                'by_type': {}
            }
