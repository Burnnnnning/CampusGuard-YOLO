"""
流服务 - 单摄像头视频流管理业务逻辑
支持 RTSP 视频流和本地视频文件检测
"""
import threading
import cv2
import time
import numpy as np
from typing import Dict, Optional
import logging
from datetime import datetime

from app.models import Camera, db
from app.config import Config
from app.services.detector_service import detector

logger = logging.getLogger(__name__)


class StreamService:
    """单摄像头视频流服务"""

    def __init__(self):
        """初始化流服务"""
        self.active_stream: Optional[Dict] = None
        self.stream_thread: Optional[threading.Thread] = None
        self.stop_event: threading.Event = threading.Event()

    def start_stream(self, source: str = None, location: str = None, source_type: str = None) -> bool:
        """
        启动视频流检测

        Args:
            source: 视频源（RTSP地址或视频文件路径）
            location: 位置描述
            source_type: 视频源类型 ('rtsp' 或 'file')

        Returns:
            是否成功启动
        """
        if self.active_stream is not None:
            logger.warning("视频流已在运行中")
            return False

        camera = Camera.get_single_camera()

        rtsp_url = source or camera.rtsp_url
        camera_location = location or camera.location
        video_source_type = source_type or camera.source_type

        if not rtsp_url:
            rtsp_url = Config.DEFAULT_VIDEO_SOURCE
            camera_location = Config.DEFAULT_CAMERA_LOCATION
            video_source_type = 'file'

        is_video_file = video_source_type == 'file'

        self.stop_event = threading.Event()

        thread = threading.Thread(
            target=self._process_stream,
            args=(rtsp_url, camera_location, is_video_file),
            daemon=True
        )
        self.stream_thread = thread
        thread.start()

        camera.rtsp_url = rtsp_url
        camera.location = camera_location
        camera.source_type = video_source_type
        camera.status = 'running'
        db.session.commit()

        logger.info(f"视频流已启动: {rtsp_url}, 类型: {video_source_type}")
        return True

    def stop_stream(self) -> bool:
        """
        停止视频流检测

        Returns:
            是否成功停止
        """
        if self.active_stream is None:
            logger.info("视频流未运行，无需停止")
            return True

        self.stop_event.set()

        if self.stream_thread and self.stream_thread.is_alive():
            self.stream_thread.join(timeout=5)

        self.active_stream = None
        self.stream_thread = None

        camera = Camera.get_single_camera()
        camera.status = 'stopped'
        db.session.commit()

        logger.info("视频流已停止")
        return True

    def _process_stream(self, rtsp_url: str, location: str, is_video_file: bool = False):
        """
        处理视频流的核心逻辑

        Args:
            rtsp_url: 视频源地址
            location: 位置描述
            is_video_file: 是否为视频文件
        """
        from app.services.event_service import event_service

        cap = cv2.VideoCapture(rtsp_url)

        if not is_video_file:
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            cap.set(cv2.CAP_PROP_FPS, Config.STREAM_FRAME_RATE)

        if not cap.isOpened():
            logger.error(f"无法打开视频流: {rtsp_url}")
            return

        self.active_stream = {
            'location': location,
            'rtsp_url': rtsp_url,
            'source_type': 'file' if is_video_file else 'rtsp',
            'start_time': datetime.now(),
            'frame_count': 0,
            'latest_frame': None,
            'latest_detections': []
        }

        try:
            while not self.stop_event.is_set():
                ret, frame = cap.read()
                if not ret:
                    if is_video_file:
                        logger.info("视频文件播放完毕")
                        break
                    else:
                        logger.warning("读取帧失败，尝试重新连接")
                        time.sleep(1)
                        cap.release()
                        cap = cv2.VideoCapture(rtsp_url)
                        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                        continue

                detections = detector.detect(frame)

                self.active_stream['frame_count'] += 1
                self.active_stream['latest_frame'] = frame
                self.active_stream['latest_detections'] = detections

                for detection in detections:
                    if detection['is_anomaly']:
                        event_service.create_event(
                            camera_id=1,
                            frame=frame,
                            detection=detection,
                            location=location
                        )

                if is_video_file:
                    cv2.waitKey(33)

        except Exception as e:
            logger.error(f"处理视频流时出错: {e}")
        finally:
            cap.release()

    def get_stream_status(self) -> Optional[Dict]:
        """
        获取流状态

        Returns:
            流状态信息
        """
        if self.active_stream:
            return {
                'camera_id': 1,
                'location': self.active_stream['location'],
                'status': 'running',
                'source_type': self.active_stream['source_type'],
                'start_time': self.active_stream['start_time'].isoformat(),
                'frame_count': self.active_stream['frame_count'],
                'latest_detections': len(self.active_stream['latest_detections']),
                'is_running': True
            }
        
        camera = Camera.get_single_camera()
        return {
            'camera_id': 1,
            'location': camera.location,
            'status': camera.status,
            'source_type': camera.source_type,
            'is_running': False
        }

    def get_latest_frame(self) -> Optional[np.ndarray]:
        """
        获取最新帧

        Returns:
            最新帧图像
        """
        if self.active_stream and self.active_stream['latest_frame'] is not None:
            return self.active_stream['latest_frame']
        return None

    def get_latest_detections(self) -> list:
        """
        获取最新检测结果

        Returns:
            检测结果列表
        """
        if self.active_stream:
            return self.active_stream['latest_detections']
        return []

    def get_camera_info(self) -> Dict:
        """
        获取摄像头信息

        Returns:
            摄像头信息
        """
        camera = Camera.get_single_camera()
        status = 'running' if self.active_stream else camera.status
        
        return {
            'id': camera.id,
            'camera_id': camera.camera_id,
            'rtsp_url': camera.rtsp_url,
            'location': camera.location,
            'status': status,
            'source_type': camera.source_type
        }

    def update_camera(self, rtsp_url: str = None, location: str = None, source_type: str = None) -> bool:
        """
        更新摄像头配置

        Args:
            rtsp_url: RTSP地址或文件路径
            location: 位置描述
            source_type: 视频源类型 ('rtsp' 或 'file')

        Returns:
            是否成功更新
        """
        try:
            camera = Camera.get_single_camera()
            
            if rtsp_url:
                camera.rtsp_url = rtsp_url
            if location is not None:
                camera.location = location
            if source_type is not None:
                camera.source_type = source_type
            
            db.session.commit()
            logger.info(f"摄像头配置已更新: source_type={source_type}")
            return True
        except Exception as e:
            db.session.rollback()
            logger.error(f"更新摄像头配置失败: {e}")
            return False


stream_service = StreamService()
