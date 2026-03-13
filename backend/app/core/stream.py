"""
视频流处理器 - 处理RTSP视频流的实时检测
"""
import cv2
import threading
import time
from datetime import datetime
from typing import Callable, Optional
from .detector import get_detector


class StreamProcessor:
    """视频流处理器 - 管理单个视频流的实时检测"""

    def __init__(self, rtsp_url: str, on_anomaly: Callable):
        """
        初始化流处理器

        Args:
            rtsp_url: RTSP流地址
            on_anomaly: 异常行为回调函数, 接收 (frame, anomaly_info)
        """
        self.rtsp_url = rtsp_url
        self.on_anomaly = on_anomaly
        self.is_running = False
        self.thread = None
        self.cap = None
        self.latest_frame = None
        self.latest_detections = None
        self.frame_count = 0
        self.anomaly_count = 0
        self.start_time = None

    def start(self):
        """启动视频流检测"""
        if self.is_running:
            return

        self.is_running = True
        self.start_time = time.time()
        self.thread = threading.Thread(target=self._process_stream, daemon=True)
        self.thread.start()
        print(f"[流处理器] 启动: {self.rtsp_url}")

    def stop(self):
        """停止视频流检测"""
        self.is_running = False
        if self.thread:
            self.thread.join(timeout=2)
        if self.cap:
            self.cap.release()
        print(f"[流处理器] 停止: {self.rtsp_url}")

    def _process_stream(self):
        """处理视频流的内部方法"""
        self.cap = cv2.VideoCapture(self.rtsp_url)
        if not self.cap.isOpened():
            print(f"[流处理器] 无法打开视频流: {self.rtsp_url}")
            return

        detector = get_detector()

        try:
            while self.is_running:
                ret, frame = self.cap.read()
                if not ret:
                    print(f"[流处理器] 读取帧失败: {self.rtsp_url}")
                    time.sleep(1)
                    continue

                # 执行检测
                detections = detector.detect(frame)

                # 更新最新帧
                self.latest_frame = frame
                self.latest_detections = detections
                self.frame_count += 1

                # 处理异常行为
                for det in detections:
                    if det['is_anomaly']:
                        self.anomaly_count += 1
                        # 触发异常回调
                        self.on_anomaly(frame, det)

                # 控制帧率
                time.sleep(0.01)

        finally:
            self.cap.release()

    def get_annotated_frame(self) -> Optional[np.ndarray]:
        """获取带标注的最新帧"""
        if self.latest_frame is None or self.latest_detections is None:
            return None

        detector = get_detector()
        return detector.draw_results(self.latest_frame, self.latest_detections)

    def get_stats(self) -> dict:
        """获取流统计信息"""
        duration = time.time() - self.start_time if self.start_time else 0
        fps = self.frame_count / duration if duration > 0 else 0

        return {
            'is_running': self.is_running,
            'frame_count': self.frame_count,
            'anomaly_count': self.anomaly_count,
            'fps': round(fps, 2),
            'duration': round(duration, 1)
        }


class StreamManager:
    """流管理器 - 管理多个视频流"""

    def __init__(self):
        """初始化流管理器"""
        self.streams = {}  # {camera_id: StreamProcessor}
        self._lock = threading.Lock()

    def start_stream(self, camera_id: int, rtsp_url: str, on_anomaly: Callable) -> bool:
        """
        启动视频流

        Args:
            camera_id: 摄像头ID
            rtsp_url: RTSP地址
            on_anomaly: 异常回调函数

        Returns:
            是否启动成功
        """
        with self._lock:
            if camera_id in self.streams:
                return False

            processor = StreamProcessor(rtsp_url, on_anomaly)
            self.streams[camera_id] = processor
            processor.start()
            return True

    def stop_stream(self, camera_id: int) -> bool:
        """
        停止视频流

        Args:
            camera_id: 摄像头ID

        Returns:
            是否停止成功
        """
        with self._lock:
            if camera_id not in self.streams:
                return False

            self.streams[camera_id].stop()
            del self.streams[camera_id]
            return True

    def stop_all(self):
        """停止所有视频流"""
        with self._lock:
            for camera_id in list(self.streams.keys()):
                self.streams[camera_id].stop()
            self.streams.clear()

    def get_stream(self, camera_id: int) -> Optional[StreamProcessor]:
        """获取指定视频流处理器"""
        return self.streams.get(camera_id)

    def get_all_stats(self) -> dict:
        """获取所有流的统计信息"""
        return {
            camera_id: processor.get_stats()
            for camera_id, processor in self.streams.items()
        }


# 全局流管理器实例
_stream_manager = None


def get_stream_manager() -> StreamManager:
    """获取流管理器实例（单例）"""
    global _stream_manager
    if _stream_manager is None:
        _stream_manager = StreamManager()
    return _stream_manager
