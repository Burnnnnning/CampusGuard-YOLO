"""
流服务 - 视频流管理业务逻辑
"""
import cv2
import time
from typing import Optional, Dict, Any, Callable
from threading import Thread, Lock

from app.models import db, Camera
from app.services.detector_service import get_detector
from app.config import Config


class StreamProcessor:
    """视频流处理器"""

    def __init__(self, camera_id: int, rtsp_url: str, location: str = None):
        """
        初始化流处理器

        Args:
            camera_id: 摄像头ID
            rtsp_url: RTSP地址
            location: 位置
        """
        self.camera_id = camera_id
        self.rtsp_url = rtsp_url
        self.location = location
        self.running = False
        self.thread = None
        self.lock = Lock()
        self.latest_frame = None
        self.latest_results = []

        # 回调函数
        self.on_anomaly_callback: Optional[Callable] = None

    def start(self):
        """启动流处理"""
        if self.running:
            return False

        self.running = True
        self.thread = Thread(target=self._process_loop, daemon=True)
        self.thread.start()
        return True

    def stop(self):
        """停止流处理"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=2)
        self.thread = None

    def _process_loop(self):
        """处理循环"""
        cap = cv2.VideoCapture(self.rtsp_url)

        try:
            detector = get_detector()

            while self.running:
                ret, frame = cap.read()
                if not ret:
                    time.sleep(0.1)
                    continue

                # 检测
                results = detector.detect(frame)

                # 处理检测到异常的情况
                if results:
                    for result in results:
                        anomaly_info = {
                            'camera_id': self.camera_id,
                            'anomaly_type': result.get('label', 'unknown'),
                            'confidence': result.get('confidence', 0),
                            'location': self.location,
                            'bbox': result.get('bbox', [])
                        }

                        if self.on_anomaly_callback:
                            self.on_anomaly_callback(frame, anomaly_info)

                # 绘制结果
                annotated_frame = detector.draw_results(frame, results)

                # 更新最新帧
                with self.lock:
                    self.latest_frame = annotated_frame
                    self.latest_results = results

                time.sleep(0.033)  # ~30 FPS

        except Exception as e:
            print(f"[流处理器] 处理错误: {e}")
        finally:
            cap.release()

    def get_annotated_frame(self) -> Optional[cv2.typing.MatLike]:
        """
        获取标注后的帧

        Returns:
            帧数据
        """
        with self.lock:
            return self.latest_frame.copy() if self.latest_frame is not None else None

    def get_stats(self) -> Dict[str, Any]:
        """
        获取流状态统计

        Returns:
            统计信息
        """
        with self.lock:
            return {
                'camera_id': self.camera_id,
                'rtsp_url': self.rtsp_url,
                'location': self.location,
                'running': self.running,
                'detections_count': len(self.latest_results)
            }


class StreamService:
    """流服务类（单例）"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.streams: Dict[int, StreamProcessor] = {}
            cls._instance.lock = Lock()
        return cls._instance

    def start_stream(self, camera_id: int, rtsp_url: str, location: str = None,
                    on_anomaly: Callable = None) -> bool:
        """
        启动视频流

        Args:
            camera_id: 摄像头ID
            rtsp_url: RTSP地址
            location: 位置
            on_anomaly: 异常回调函数

        Returns:
            是否成功
        """
        with self.lock:
            if camera_id in self.streams:
                return False

            # 检查是否超过最大流数量
            if len(self.streams) >= Config.MAX_STREAMS:
                print(f"[流服务] 已达到最大流数量: {Config.MAX_STREAMS}")
                return False

            # 创建摄像头记录
            self._create_camera_record(camera_id, rtsp_url, location)

            # 创建并启动处理器
            processor = StreamProcessor(camera_id, rtsp_url, location)
            processor.on_anomaly_callback = on_anomaly
            success = processor.start()

            if success:
                self.streams[camera_id] = processor
                print(f"[流服务] 摄像头 {camera_id} 流已启动")
            else:
                print(f"[流服务] 摄像头 {camera_id} 流启动失败")

            return success

    def stop_stream(self, camera_id: int) -> bool:
        """
        停止视频流

        Args:
            camera_id: 摄像头ID

        Returns:
            是否成功
        """
        with self.lock:
            if camera_id not in self.streams:
                return False

            processor = self.streams[camera_id]
            processor.stop()
            del self.streams[camera_id]

            # 更新摄像头状态
            self._update_camera_status(camera_id, 'stopped')

            print(f"[流服务] 摄像头 {camera_id} 流已停止")
            return True

    def get_stream(self, camera_id: int) -> Optional[StreamProcessor]:
        """
        获取流处理器

        Args:
            camera_id: 摄像头ID

        Returns:
            流处理器
        """
        with self.lock:
            return self.streams.get(camera_id)

    def get_all_stats(self) -> List[Dict]:
        """
        获取所有流的状态

        Returns:
            状态列表
        """
        with self.lock:
            return [processor.get_stats() for processor in self.streams.values()]

    def _create_camera_record(self, camera_id: int, rtsp_url: str, location: str):
        """创建摄像头记录"""
        try:
            camera = Camera.query.filter_by(camera_id=camera_id).first()
            if not camera:
                camera = Camera(
                    camera_id=camera_id,
                    rtsp_url=rtsp_url,
                    location=location,
                    status='running'
                )
                db.session.add(camera)
            else:
                camera.rtsp_url = rtsp_url
                camera.location = location
                camera.status = 'running'
            db.session.commit()
        except Exception as e:
            print(f"[流服务] 创建摄像头记录失败: {e}")

    def _update_camera_status(self, camera_id: int, status: str):
        """更新摄像头状态"""
        try:
            camera = Camera.query.filter_by(camera_id=camera_id).first()
            if camera:
                camera.status = status
                db.session.commit()
        except Exception as e:
            print(f"[流服务] 更新摄像头状态失败: {e}")
