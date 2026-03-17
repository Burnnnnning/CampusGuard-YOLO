"""
流服务 - 视频流管理业务逻辑
支持 RTSP 视频流和本地视频文件检测
"""
import threading
import cv2
import time
from typing import Dict, List, Optional
import logging
from datetime import datetime

from app.models import Camera, db
from app.config import Config
from app.services.detector_service import detector

logger = logging.getLogger(__name__)


class StreamService:
    """视频流服务 - 管理视频流的接入与分发"""

    def __init__(self):
        """初始化流服务"""
        self.active_streams: Dict[int, Dict] = {}  # 活跃的视频流
        self.stream_threads: Dict[int, threading.Thread] = {}  # 流处理线程
        self.stop_events: Dict[int, threading.Event] = {}  # 停止事件

    def start_stream(self, camera_id: int) -> bool:
        """
        启动指定摄像头的视频流检测

        Args:
            camera_id: 摄像头ID

        Returns:
            是否成功启动
        """
        # 检查是否已存在活跃流
        if camera_id in self.active_streams:
            logger.warning(f"摄像头 {camera_id} 的流已存在")
            return False

        # 从数据库获取摄像头信息
        camera = Camera.query.filter_by(camera_id=camera_id).first()
        if not camera:
            logger.error(f"摄像头 {camera_id} 不存在")
            return False

        # 创建停止事件
        stop_event = threading.Event()
        self.stop_events[camera_id] = stop_event

        # 创建并启动检测线程
        thread = threading.Thread(
            target=self._process_stream,
            args=(camera, stop_event),
            daemon=True
        )
        self.stream_threads[camera_id] = thread
        thread.start()

        # 更新摄像头状态
        camera.status = 'running'
        db.session.commit()

        logger.info(f"摄像头 {camera_id} 的视频流已启动")
        return True

    def stop_stream(self, camera_id: int) -> bool:
        """
        停止指定摄像头的视频流检测

        Args:
            camera_id: 摄像头ID

        Returns:
            是否成功停止
        """
        if camera_id not in self.active_streams:
            logger.warning(f"摄像头 {camera_id} 的流不存在")
            return False

        # 设置停止事件
        stop_event = self.stop_events.get(camera_id)
        if stop_event:
            stop_event.set()

        # 等待线程结束
        thread = self.stream_threads.get(camera_id)
        if thread and thread.is_alive():
            thread.join(timeout=5)

        # 清理资源
        self.active_streams.pop(camera_id, None)
        self.stream_threads.pop(camera_id, None)
        self.stop_events.pop(camera_id, None)

        # 更新摄像头状态
        camera = Camera.query.filter_by(camera_id=camera_id).first()
        if camera:
            camera.status = 'stopped'
            db.session.commit()

        logger.info(f"摄像头 {camera_id} 的视频流已停止")
        return True

    def _process_stream(self, camera: Camera, stop_event: threading.Event):
        """
        处理视频流的核心逻辑

        Args:
            camera: 摄像头模型对象
            stop_event: 停止事件
        """
        from app.services.event_service import event_service

        rtsp_url = camera.rtsp_url
        cap = cv2.VideoCapture(rtsp_url)

        # 配置视频流参数以减少延迟
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        cap.set(cv2.CAP_PROP_FPS, Config.STREAM_FRAME_RATE)

        if not cap.isOpened():
            logger.error(f"无法打开摄像头 {camera.camera_id} 的视频流: {rtsp_url}")
            return

        # 初始化活跃流信息
        self.active_streams[camera.camera_id] = {
            'camera_id': camera.camera_id,
            'location': camera.location,
            'rtsp_url': rtsp_url,
            'start_time': datetime.now(),
            'frame_count': 0,
            'latest_frame': None,
            'latest_detections': []
        }

        try:
            while not stop_event.is_set():
                ret, frame = cap.read()
                if not ret:
                    logger.warning(f"读取摄像头 {camera.camera_id} 的帧失败")
                    # 尝试重新连接
                    time.sleep(1)
                    cap.release()
                    cap = cv2.VideoCapture(rtsp_url)
                    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                    continue

                # 执行检测
                detections = detector.detect(frame)

                # 更新活跃流信息
                self.active_streams[camera.camera_id]['frame_count'] += 1
                self.active_streams[camera.camera_id]['latest_frame'] = frame
                self.active_streams[camera.camera_id]['latest_detections'] = detections

                # 检测到异常行为，触发报警
                for detection in detections:
                    if detection['is_anomaly']:
                        event_service.create_event(
                            camera_id=camera.camera_id,
                            frame=frame,
                            detection=detection,
                            location=camera.location
                        )

        except Exception as e:
            logger.error(f"处理视频流时出错: {e}")
        finally:
            cap.release()

    def get_stream_status(self, camera_id: int) -> Optional[Dict]:
        """
        获取指定摄像头的流状态

        Args:
            camera_id: 摄像头ID

        Returns:
            流状态信息
        """
        stream_info = self.active_streams.get(camera_id)
        if stream_info:
            return {
                'camera_id': stream_info['camera_id'],
                'location': stream_info['location'],
                'status': 'running',
                'start_time': stream_info['start_time'].isoformat(),
                'frame_count': stream_info['frame_count'],
                'latest_detections': len(stream_info['latest_detections'])
            }
        return None

    def get_all_stream_statuses(self) -> List[Dict]:
        """
        获取所有活跃流的列表

        Returns:
            所有活跃流的列表
        """
        statuses = []
        for camera_id, stream_info in self.active_streams.items():
            statuses.append({
                'camera_id': stream_info['camera_id'],
                'location': stream_info['location'],
                'status': 'running',
                'start_time': stream_info['start_time'].isoformat(),
                'frame_count': stream_info['frame_count']
            })
        return statuses

    def get_latest_frame(self, camera_id: int) -> Optional[np.ndarray]:
        """
        获取指定摄像头的最新帧

        Args:
            camera_id: 摄像头ID

        Returns:
            最新帧图像
        """
        import numpy as np
        stream_info = self.active_streams.get(camera_id)
        if stream_info and stream_info['latest_frame'] is not None:
            return stream_info['latest_frame']
        return None

    def get_latest_detections(self, camera_id: int) -> List[Dict]:
        """
        获取指定摄像头的最新检测结果

        Args:
            camera_id: 摄像头ID

        Returns:
            检测结果列表
        """
        stream_info = self.active_streams.get(camera_id)
        if stream_info:
            return stream_info['latest_detections']
        return []

    def add_camera(self, camera_id: int, rtsp_url: str, location: str = "") -> bool:
        """
        添加新的摄像头

        Args:
            camera_id: 摄像头ID
            rtsp_url: RTSP 地址
            location: 位置描述

        Returns:
            是否成功添加
        """
        try:
            # 检查是否已存在
            existing = Camera.query.filter_by(camera_id=camera_id).first()
            if existing:
                logger.warning(f"摄像头 {camera_id} 已存在")
                return False

            camera = Camera(
                camera_id=camera_id,
                rtsp_url=rtsp_url,
                location=location,
                status='stopped'
            )
            db.session.add(camera)
            db.session.commit()

            logger.info(f"摄像头 {camera_id} 已添加")
            return True

        except Exception as e:
            db.session.rollback()
            logger.error(f"添加摄像头失败: {e}")
            return False

    def delete_camera(self, camera_id: int) -> bool:
        """
        删除摄像头

        Args:
            camera_id: 摄像头ID

        Returns:
            是否成功删除
        """
        try:
            # 先停止流
            if camera_id in self.active_streams:
                self.stop_stream(camera_id)

            camera = Camera.query.filter_by(camera_id=camera_id).first()
            if not camera:
                logger.warning(f"摄像头 {camera_id} 不存在")
                return False

            db.session.delete(camera)
            db.session.commit()

            logger.info(f"摄像头 {camera_id} 已删除")
            return True

        except Exception as e:
            db.session.rollback()
            logger.error(f"删除摄像头失败: {e}")
            return False

    def get_all_cameras(self) -> List[Dict]:
        """
        获取所有摄像头列表

        Returns:
            摄像头列表
        """
        cameras = Camera.query.all()
        result = []
        for camera in cameras:
            status = self.active_streams.get(camera.camera_id, {}).get('status', camera.status)
            result.append({
                'id': camera.id,
                'camera_id': camera.camera_id,
                'rtsp_url': camera.rtsp_url,
                'location': camera.location,
                'status': status
            })
        return result

    def get_camera(self, camera_id: int) -> Optional[Dict]:
        """
        获取指定摄像头的详细信息

        Args:
            camera_id: 摄像头ID

        Returns:
            摄像头信息
        """
        camera = Camera.query.filter_by(camera_id=camera_id).first()
        if not camera:
            return None

        status = self.active_streams.get(camera.camera_id, {}).get('status', camera.status)

        return {
            'id': camera.id,
            'camera_id': camera.camera_id,
            'rtsp_url': camera.rtsp_url,
            'location': camera.location,
            'status': status
        }


# 全局流服务实例
stream_service = StreamService()
