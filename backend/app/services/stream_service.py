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
import queue
import os

from app.models import Camera, db
from app.config import Config
from app.services.detector_service import detector
from app.services.event_service import event_service

logger = logging.getLogger(__name__)

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))


def resolve_video_source(source: str, source_type: str) -> str:
    """
    解析视频源路径
    
    Args:
        source: 视频源路径（可以是相对路径或绝对路径）
        source_type: 视频源类型 ('rtsp' 或 'file')
    
    Returns:
        解析后的视频源路径
    """
    if source_type == 'rtsp':
        return source
    
    if os.path.isabs(source):
        return source
    
    return os.path.join(BACKEND_DIR, source)


def get_app():
    """延迟获取 Flask 应用实例，避免循环导入"""
    from app import create_app
    return create_app()


class StreamService:
    """单摄像头视频流服务"""

    def __init__(self):
        """初始化流服务"""
        self.active_stream: Optional[Dict] = None
        self.stream_thread: Optional[threading.Thread] = None
        self.detection_thread: Optional[threading.Thread] = None
        self.stop_event: threading.Event = threading.Event()
        self.event_queue = queue.Queue()
        self.frame_queue = queue.Queue(maxsize=2)
        self.event_worker_thread = threading.Thread(target=self._process_event_queue, daemon=True)
        self.event_worker_thread.start()
        self.last_event_time = {}
        self.event_cooldown = 3.0
        # 待处理事件 - 存储延迟截屏的事件
        self.pending_events = {}  # {anomaly_type: {'detection': detection, 'location': location, 'timer': timer}}
        self.screenshot_delay = 3.0  # 截屏间隔时间（秒）
        # 持续截屏状态 - 跟踪每种异常类型的持续截屏定时器
        self.continuous_screenshot_timers = {}  # {anomaly_type: {'timer': timer, 'location': location}}

    def start_stream(self, source: str = None, location: str = None, source_type: str = None) -> bool:
        """
        启动视频流检测

        Args:
            source: 视频源（RTSP地址或视频文件路径）
            location: 位置描述
            source_type: 视频源类型 ('rtsp' 或 'file')

        Returns:
            是否成功启动（如果已在运行也返回True）
        """
        if self.active_stream is not None:
            logger.info("视频流已在运行中，无需重新启动")
            return True

        camera = Camera.get_single_camera()

        video_source = source or camera.url
        camera_location = location or camera.location
        video_source_type = source_type or camera.source_type

        if not video_source:
            video_source = Config.DEFAULT_VIDEO_SOURCE
            camera_location = Config.DEFAULT_CAMERA_LOCATION
            video_source_type = 'file'

        resolved_source = resolve_video_source(video_source, video_source_type)
        is_video_file = video_source_type == 'file'

        self.stop_event = threading.Event()

        thread = threading.Thread(
            target=self._process_stream,
            args=(resolved_source, camera_location, is_video_file),
            daemon=True
        )
        self.stream_thread = thread
        thread.start()

        camera.url = video_source
        camera.location = camera_location
        camera.source_type = video_source_type
        camera.status = 'running'
        db.session.commit()

        logger.info(f"视频流已启动: {resolved_source}, 类型: {video_source_type}")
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

        # 取消所有待处理的延迟截屏定时器
        for anomaly_type, pending in list(self.pending_events.items()):
            if pending['timer']:
                pending['timer'].cancel()
        self.pending_events.clear()
        logger.info("已取消所有待处理的延迟截屏任务")

        # 清除所有持续截屏任务
        self.continuous_screenshot_timers.clear()
        logger.info("已清除所有持续截屏任务")

        if self.stream_thread and self.stream_thread.is_alive():
            self.stream_thread.join(timeout=5)

        self.active_stream = None
        self.stream_thread = None

        camera = Camera.get_single_camera()
        camera.status = 'stopped'
        db.session.commit()

        logger.info("视频流已停止")
        return True

    def _process_event_queue(self):
        """异步处理事件队列，避免阻塞主视频流"""
        app = get_app()
        while True:
            try:
                event_data = self.event_queue.get()
                if event_data is None:  # 终止信号
                    break

                # 使用应用上下文处理数据库操作
                with app.app_context():
                    try:
                        event_service.create_event(
                            camera_id=event_data['camera_id'],
                            frame=event_data['frame'],
                            detection=event_data['detection'],
                            location=event_data['location']
                        )
                    except Exception as e:
                        logger.error(f"处理事件失败: {e}")
                    finally:
                        self.event_queue.task_done()
            except Exception as e:
                logger.error(f"事件队列处理出错: {e}")

    def _process_stream(self, rtsp_url: str, location: str, is_video_file: bool = False):
        """
        处理视频流的核心逻辑 - 只负责读取帧

        Args:
            rtsp_url: 视频源地址
            location: 位置描述
            is_video_file: 是否为视频文件
        """
        cap = cv2.VideoCapture(rtsp_url)

        if not is_video_file:
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            cap.set(cv2.CAP_PROP_FPS, Config.STREAM_FRAME_RATE)

        if not cap.isOpened():
            logger.error(f"无法打开视频流: {rtsp_url}")
            return

        self.active_stream = {
            'location': location,
            'url': rtsp_url,
            'source_type': 'file' if is_video_file else 'rtsp',
            'start_time': datetime.now(),
            'frame_count': 0,
            'latest_frame': None,
            'latest_detections': [],
            'fps': 0,
            'detection_fps': 0
        }
        
        fps_start_time = time.time()
        fps_frame_count = 0

        self.detection_thread = threading.Thread(
            target=self._detection_worker,
            args=(location,),
            daemon=True
        )
        self.detection_thread.start()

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

                fps_frame_count += 1
                current_time = time.time()
                elapsed = current_time - fps_start_time
                if elapsed >= 1.0:
                    self.active_stream['fps'] = int(fps_frame_count / elapsed)
                    fps_frame_count = 0
                    fps_start_time = current_time

                self.active_stream['frame_count'] += 1
                self.active_stream['latest_frame'] = frame

                try:
                    self.frame_queue.put_nowait(frame.copy())
                except queue.Full:
                    pass

                if is_video_file:
                    cv2.waitKey(33)

        except Exception as e:
            logger.error(f"处理视频流时出错: {e}")
        finally:
            cap.release()

    def _schedule_delayed_screenshot(self, anomaly_type: str, frame: np.ndarray, detection: Dict, location: str):
        """
        安排持续截屏任务 - 检测到异常后每3秒截一次图，直到不再检测到异常

        Args:
            anomaly_type: 异常类型
            frame: 当前帧
            detection: 检测结果
            location: 位置描述
        """
        # 如果已有同类型的持续截屏任务在运行，不需要重新启动
        if anomaly_type in self.continuous_screenshot_timers:
            # 已在持续截屏中，只需更新最后检测时间
            self.last_event_time[anomaly_type] = time.time()
            return

        # 启动新的持续截屏任务
        def continuous_capture():
            """持续截屏函数"""
            try:
                while anomaly_type in self.continuous_screenshot_timers:
                    latest_frame = self.get_latest_frame()
                    if latest_frame is not None:
                        new_detections = detector.detect(latest_frame)
                        target_detection = None
                        for det in new_detections:
                            if det['class_name_cn'] == anomaly_type and det['is_anomaly']:
                                target_detection = det
                                break
                        
                        if target_detection is not None:
                            self.event_queue.put({
                                'camera_id': 1,
                                'frame': latest_frame.copy(),
                                'detection': target_detection,
                                'location': location
                            })
                            logger.info(f"持续截屏: {anomaly_type}, 置信度: {target_detection['confidence']:.2f}")
                        else:
                            logger.info(f"持续截屏: 当前帧未检测到 {anomaly_type}")

                    time.sleep(self.screenshot_delay)

                    if anomaly_type not in self.continuous_screenshot_timers:
                        break

                    last_time = self.last_event_time.get(anomaly_type, 0)
                    if time.time() - last_time > 5.0:
                        logger.info(f"停止持续截屏: {anomaly_type}, 超过5秒未检测到")
                        if anomaly_type in self.continuous_screenshot_timers:
                            del self.continuous_screenshot_timers[anomaly_type]
                        break

            except Exception as e:
                logger.error(f"持续截屏任务执行失败: {e}")
                if anomaly_type in self.continuous_screenshot_timers:
                    del self.continuous_screenshot_timers[anomaly_type]

        self.last_event_time[anomaly_type] = time.time()
        self.continuous_screenshot_timers[anomaly_type] = {
            'location': location,
            'thread': None
        }
        
        capture_thread = threading.Thread(target=continuous_capture, daemon=True)
        capture_thread.start()
        self.continuous_screenshot_timers[anomaly_type]['thread'] = capture_thread
        
        logger.info(f"启动持续截屏: {anomaly_type}, 每{self.screenshot_delay}秒截一次")

    def _detection_worker(self, location: str):
        """检测线程 - 独立运行YOLO检测"""
        detection_count = 0
        detection_start_time = time.time()
        
        while not self.stop_event.is_set():
            try:
                frame = self.frame_queue.get(timeout=0.1)
            except queue.Empty:
                continue

            try:
                detections = detector.detect(frame)
                
                detection_count += 1
                current_time = time.time()
                elapsed = current_time - detection_start_time
                if elapsed >= 1.0:
                    self.active_stream['detection_fps'] = int(detection_count / elapsed)
                    detection_count = 0
                    detection_start_time = current_time

                if self.active_stream:
                    self.active_stream['latest_detections'] = detections

                    for detection in detections:
                        if detection['is_anomaly']:
                            anomaly_type = detection['class_name_cn']
                            last_time = self.last_event_time.get(anomaly_type, 0)

                            # 检查冷却期
                            if current_time - last_time >= self.event_cooldown:
                                self.last_event_time[anomaly_type] = current_time

                                # 添加延迟截屏逻辑
                                self._schedule_delayed_screenshot(
                                    anomaly_type,
                                    frame.copy(),
                                    detection,
                                    location
                                )
            except Exception as e:
                logger.error(f"检测线程出错: {e}")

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
                'fps': self.active_stream.get('fps', 0),
                'detection_fps': self.active_stream.get('detection_fps', 0),
                'is_running': True
            }
        
        camera = Camera.get_single_camera()
        return {
            'camera_id': 1,
            'location': camera.location,
            'status': camera.status,
            'source_type': camera.source_type,
            'fps': 0,
            'detection_fps': 0,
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
            'url': camera.url,
            'location': camera.location,
            'status': status,
            'source_type': camera.source_type
        }

    def update_camera(self, url: str = None, location: str = None, source_type: str = None) -> bool:
        """
        更新摄像头配置

        Args:
            url: RTSP地址或文件路径
            location: 位置描述
            source_type: 视频源类型 ('rtsp' 或 'file')

        Returns:
            是否成功更新
        """
        try:
            camera = Camera.get_single_camera()
            
            if url:
                camera.url = url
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
