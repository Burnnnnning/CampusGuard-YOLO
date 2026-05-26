"""
流服务 - 多摄像头视频流管理业务逻辑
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
from app.services.crowd_service import crowd_service
from app.services.fall_down_service import fall_down_service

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
    """多摄像头视频流服务"""

    def __init__(self):
        """初始化流服务"""
        self.active_streams: Dict[int, Dict] = {}
        self.stream_threads: Dict[int, threading.Thread] = {}
        self.detection_threads: Dict[int, threading.Thread] = {}
        self.stop_events: Dict[int, threading.Event] = {}
        self.event_queue = queue.Queue()
        self.frame_queues: Dict[int, queue.Queue] = {}
        self.event_worker_thread = threading.Thread(target=self._process_event_queue, daemon=True)
        self.event_worker_thread.start()
        self.last_event_time = {}
        self.event_cooldown = 3.0
        self.detection_interval = 3  # 每3帧检测一次，平衡性能和检测频率
        self.detection_enabled = True  # YOLO检测开关

    def start_stream(self, source: str = None, location: str = None, source_type: str = None, camera_id: int = None) -> bool:
        """
        启动视频流检测

        Args:
            source: 视频源（RTSP地址或视频文件路径）
            location: 位置描述
            source_type: 视频源类型 ('rtsp' 或 'file')
            camera_id: 摄像头ID

        Returns:
            是否成功启动
        """
        if camera_id is None:
            camera_id = 1

        if camera_id in self.active_streams:
            logger.info(f"摄像头 {camera_id} 视频流已在运行中")
            return True

        camera = Camera.get_camera_by_id(camera_id)
        if not camera:
            logger.error(f"摄像头 {camera_id} 不存在")
            return False

        video_source = source or camera.url
        camera_location = location or camera.location
        video_source_type = source_type or camera.source_type

        if not video_source:
            video_source = Config.DEFAULT_VIDEO_SOURCE
            camera_location = Config.DEFAULT_CAMERA_LOCATION
            video_source_type = 'file'

        resolved_source = resolve_video_source(video_source, video_source_type)
        is_video_file = video_source_type == 'file'

        stop_event = threading.Event()
        self.stop_events[camera_id] = stop_event

        frame_queue = queue.Queue(maxsize=5)  # 增加队列大小，减少丢帧
        self.frame_queues[camera_id] = frame_queue

        thread = threading.Thread(
            target=self._process_stream,
            args=(camera_id, resolved_source, camera_location, is_video_file),
            daemon=True
        )
        self.stream_threads[camera_id] = thread
        thread.start()

        camera.status = 'running'
        db.session.commit()

        logger.info(f"摄像头 {camera_id} 视频流已启动: {resolved_source}")
        return True

    def stop_stream(self, camera_id: int = None) -> bool:
        """
        停止视频流检测

        Args:
            camera_id: 摄像头ID，如果为None则停止所有

        Returns:
            是否成功停止
        """
        if camera_id is None:
            for cid in list(self.active_streams.keys()):
                self._stop_single_stream(cid)
            return True
        
        return self._stop_single_stream(camera_id)

    def _stop_single_stream(self, camera_id: int) -> bool:
        """停止单个视频流"""
        if camera_id not in self.active_streams:
            logger.info(f"摄像头 {camera_id} 视频流未运行")
            return True

        if camera_id in self.stop_events:
            self.stop_events[camera_id].set()

        if camera_id in self.stream_threads and self.stream_threads[camera_id].is_alive():
            self.stream_threads[camera_id].join(timeout=5)

        if camera_id in self.active_streams:
            del self.active_streams[camera_id]
        if camera_id in self.stream_threads:
            del self.stream_threads[camera_id]
        if camera_id in self.detection_threads:
            del self.detection_threads[camera_id]
        if camera_id in self.stop_events:
            del self.stop_events[camera_id]
        if camera_id in self.frame_queues:
            del self.frame_queues[camera_id]

        camera = Camera.get_camera_by_id(camera_id)
        if camera:
            camera.status = 'stopped'
            db.session.commit()

        logger.info(f"摄像头 {camera_id} 视频流已停止")
        return True

    def _process_event_queue(self):
        """异步处理事件队列，避免阻塞主视频流"""
        app = get_app()
        while True:
            try:
                event_data = self.event_queue.get()
                if event_data is None:
                    break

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

    def _process_stream(self, camera_id: int, rtsp_url: str, location: str, is_video_file: bool = False):
        """
        处理视频流的核心逻辑 - 只负责读取帧

        Args:
            camera_id: 摄像头ID
            rtsp_url: 视频源地址
            location: 位置描述
            is_video_file: 是否为视频文件
        """
        # 尝试使用硬件加速后端
        backends = [
            (cv2.CAP_FFMPEG, 'FFMPEG'),
            (cv2.CAP_MSMF, 'MSMF'),  # Windows Media Foundation
            (cv2.CAP_ANY, 'DEFAULT')
        ]
        
        cap = None
        used_backend = 'UNKNOWN'
        for backend_id, backend_name in backends:
            try:
                cap = cv2.VideoCapture(rtsp_url, backend_id)
                if cap.isOpened():
                    used_backend = backend_name
                    logger.info(f"摄像头 {camera_id} 使用视频后端: {backend_name}")
                    break
                else:
                    cap.release()
            except Exception as e:
                logger.debug(f"后端 {backend_name} 初始化失败: {e}")
                continue
        
        if cap is None or not cap.isOpened():
            logger.error(f"无法打开视频流: {rtsp_url}")
            return
        
        # 视频流性能诊断 - 获取原始属性
        original_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        original_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        original_fps = cap.get(cv2.CAP_PROP_FPS)
        fourcc = int(cap.get(cv2.CAP_PROP_FOURCC))
        codec = "".join([chr((fourcc >> 8 * i) & 0xFF) for i in range(4)])
        logger.info(f"摄像头 {camera_id} 视频源属性: {original_width}x{original_height} @ {original_fps:.1f} FPS, 编码: {codec}")
        
        # OpenCV性能优化配置
        resolution_scale = Config.VIDEO_RESOLUTION_SCALE  # 分辨率缩放因子
        if resolution_scale < 1.0 and original_width > 640:
            target_width = int(original_width * resolution_scale)
            target_height = int(original_height * resolution_scale)
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, target_width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, target_height)
            logger.info(f"摄像头 {camera_id} 分辨率优化: {original_width}x{original_height} -> {target_width}x{target_height}")
        
        if not is_video_file:
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            cap.set(cv2.CAP_PROP_FPS, Config.STREAM_FRAME_RATE)

        if not cap.isOpened():
            logger.error(f"无法打开视频流: {rtsp_url}")
            return

        self.active_streams[camera_id] = {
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

        detection_thread = threading.Thread(
            target=self._detection_worker,
            args=(camera_id, location),
            daemon=True
        )
        self.detection_threads[camera_id] = detection_thread
        detection_thread.start()

        try:
            while camera_id in self.stop_events and not self.stop_events[camera_id].is_set():
                ret, frame = cap.read()
                if not ret:
                    if is_video_file:
                        logger.info(f"摄像头 {camera_id} 视频文件播放完毕")
                        break
                    else:
                        logger.warning(f"摄像头 {camera_id} 读取帧失败，尝试重新连接")
                        time.sleep(1)
                        cap.release()
                        cap = cv2.VideoCapture(rtsp_url)
                        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                        continue

                fps_frame_count += 1
                current_time = time.time()
                elapsed = current_time - fps_start_time
                if elapsed >= 1.0:
                    current_fps = int(fps_frame_count / elapsed)
                    if camera_id in self.active_streams:
                        self.active_streams[camera_id]['fps'] = current_fps
                    # 每5秒记录一次解码性能
                    if int(current_time) % 5 == 0:
                        logger.info(f"摄像头 {camera_id} 解码帧率: {current_fps} FPS, 累计帧数: {self.active_streams[camera_id]['frame_count']}")
                    fps_frame_count = 0
                    fps_start_time = current_time

                if camera_id in self.active_streams:
                    self.active_streams[camera_id]['frame_count'] += 1
                    self.active_streams[camera_id]['latest_frame'] = frame

                if camera_id in self.frame_queues:
                    try:
                        self.frame_queues[camera_id].put_nowait(frame.copy())
                    except queue.Full:
                        pass

                if is_video_file:
                    time.sleep(0.033)

        except Exception as e:
            logger.error(f"处理视频流时出错: {e}")
        finally:
            cap.release()

    def _detection_worker(self, camera_id: int, location: str):
        """检测线程 - 独立运行YOLO检测，采用跳帧策略"""
        detection_count = 0
        detection_start_time = time.time()
        frame_count = 0
        
        while camera_id in self.stop_events and not self.stop_events[camera_id].is_set():
            try:
                if camera_id not in self.frame_queues:
                    break
                # 每20帧记录一次队列状态
                if frame_count % 20 == 0:
                    queue_size = self.frame_queues[camera_id].qsize()
                    logger.debug(f"摄像头 {camera_id} 帧队列大小: {queue_size}/5, 帧计数: {frame_count}")
                frame = self.frame_queues[camera_id].get(timeout=0.1)
            except queue.Empty:
                continue

            try:
                frame_count += 1
                if not self.detection_enabled:
                    if camera_id in self.active_streams:
                        self.active_streams[camera_id]['latest_detections'] = []
                    continue

                if frame_count % self.detection_interval != 0:
                    continue

                # 使用带跟踪功能的检测
                detections = detector.detect_with_tracking(frame, camera_id)
                
                detection_count += 1
                current_time = time.time()
                elapsed = current_time - detection_start_time
                if elapsed >= 1.0:
                    if camera_id in self.active_streams:
                        self.active_streams[camera_id]['detection_fps'] = int(detection_count / elapsed)
                    detection_count = 0
                    detection_start_time = current_time

                if camera_id in self.active_streams:
                    # 人群聚集检测
                    crowd_events = crowd_service.detect_crowd_from_detections(
                        camera_id, detections, frame.shape
                    )

                    # 处理人群聚集事件
                    for crowd_event in crowd_events:
                        # 使用聚集签名区分不同位置的聚集
                        event_key = f"{camera_id}_人群聚集_{crowd_event.get('signature', 'default')}"
                        last_time = self.last_event_time.get(event_key, 0)

                        if current_time - last_time >= self.event_cooldown:
                            self.last_event_time[event_key] = current_time
                            self.event_queue.put({
                                'camera_id': camera_id,
                                'frame': frame.copy(),
                                'detection': crowd_event,
                                'location': location
                            })

                    # 摔倒延迟告警处理
                    fall_down_alerts, updated_fall_downs = fall_down_service.process_fall_down_detection(
                        camera_id, detections
                    )

                    # 更新检测结果，将摔倒状态信息合并
                    updated_detections = []
                    for d in detections:
                        if d.get('class_name') == 'fall down':
                            for fd in updated_fall_downs:
                                if fd['bbox'] == d['bbox']:
                                    updated_detections.append(fd)
                                    break
                            else:
                                updated_detections.append(d)
                        else:
                            updated_detections.append(d)
                    
                    self.active_streams[camera_id]['latest_detections'] = updated_detections

                    for fall_down_alert in fall_down_alerts:
                        self.event_queue.put({
                            'camera_id': camera_id,
                            'frame': frame.copy(),
                            'detection': fall_down_alert,
                            'location': location
                        })
            except Exception as e:
                logger.error(f"检测线程出错: {e}")

    def toggle_detection(self, enabled: bool = None) -> bool:
        """
        切换YOLO检测状态

        Args:
            enabled: 是否启用检测，为None则切换状态

        Returns:
            当前的检测启用状态
        """
        if enabled is None:
            self.detection_enabled = not self.detection_enabled
        else:
            self.detection_enabled = enabled
        status = "启用" if self.detection_enabled else "关闭"
        logger.info(f"YOLO检测已{status}")
        return self.detection_enabled

    def get_stream_status(self, camera_id: int = None) -> Optional[Dict]:
        """
        获取流状态

        Args:
            camera_id: 摄像头ID，如果为None则返回所有

        Returns:
            流状态信息
        """
        # 未指定 camera_id：返回所有活跃流的列表
        if camera_id is None:
            result = []
            for cid, stream in self.active_streams.items():
                camera = Camera.get_camera_by_id(cid)
                result.append({
                    'camera_id': cid,
                    'location': stream['location'],
                    'status': 'running',
                    'source_type': stream['source_type'],
                    'start_time': stream['start_time'].isoformat(),
                    'frame_count': stream['frame_count'],
                    'latest_detections': len(stream['latest_detections']),
                    'fps': stream.get('fps', 0),
                    'detection_fps': stream.get('detection_fps', 0),
                    'is_running': True,
                    'detection_enabled': self.detection_enabled
                })
            return result

        # 流正在运行：从内存中取实时数据
        if camera_id in self.active_streams:
            stream = self.active_streams[camera_id]
            return {
                'camera_id': camera_id,
                'location': stream['location'],
                'status': 'running',
                'source_type': stream['source_type'],
                'start_time': stream['start_time'].isoformat(),
                'frame_count': stream['frame_count'],
                'latest_detections': len(stream['latest_detections']),
                'fps': stream.get('fps', 0),
                'detection_fps': stream.get('detection_fps', 0),
                'is_running': True,
                'detection_enabled': self.detection_enabled
            }

        # 流未运行但数据库有记录：返回静态配置信息
        camera = Camera.get_camera_by_id(camera_id)
        if camera:
            return {
                'camera_id': camera_id,
                'location': camera.location,
                'status': camera.status,
                'source_type': camera.source_type,
                'fps': 0,
                'detection_fps': 0,
                'is_running': False,
                'detection_enabled': self.detection_enabled
            }

        # 摄像头不存在：返回全兜底默认值
        return {
            'camera_id': camera_id,
            'location': '',
            'status': 'stopped',
            'source_type': 'file',
            'fps': 0,
            'detection_fps': 0,
            'is_running': False,
            'detection_enabled': self.detection_enabled
        }

    def get_latest_frame(self, camera_id: int = None) -> Optional[np.ndarray]:
        """
        获取最新帧

        Args:
            camera_id: 摄像头ID

        Returns:
            最新帧图像
        """
        if camera_id is None:
            camera_id = 1
        
        if camera_id in self.active_streams and self.active_streams[camera_id]['latest_frame'] is not None:
            return self.active_streams[camera_id]['latest_frame']
        return None

    def get_latest_detections(self, camera_id: int = None) -> list:
        """
        获取最新检测结果

        Args:
            camera_id: 摄像头ID

        Returns:
            检测结果列表
        """
        if camera_id is None:
            camera_id = 1
        
        if camera_id in self.active_streams:
            return self.active_streams[camera_id]['latest_detections']
        return []


stream_service = StreamService()
