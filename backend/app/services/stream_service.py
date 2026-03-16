"""
流服务 - 视频流管理业务逻辑
支持 RTSP 视频流和本地视频文件检测
"""
import cv2
import time
import os
from typing import Optional, Dict, Any, Callable, List
from threading import Thread, Lock

from app.models import db, Camera
from app.services.detector_service import get_detector
from app.config import Config


class StreamProcessor:
    """视频流处理器 - 支持 RTSP 和本地视频文件"""

    def __init__(self, camera_id: int, source: str, location: str = None, is_video_file: bool = False):
        """
        初始化流处理器

        Args:
            camera_id: 摄像头ID
            source: RTSP地址或视频文件路径
            location: 位置
            is_video_file: 是否为视频文件
        """
        self.camera_id = camera_id
        self.source = source
        self.location = location
        self.is_video_file = is_video_file
        self.running = False
        self.thread = None
        self.lock = Lock()
        self.latest_frame = None
        self.latest_results = []

        # 视频文件特有属性
        self.frame_count = 0
        self.total_frames = 0
        self.fps = 0
        self.detected_anomalies = []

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
            self.thread.join(timeout=5)
        self.thread = None

    def _process_loop(self):
        """处理循环"""
        cap = cv2.VideoCapture(self.source)

        try:
            # 获取视频信息（如果是视频文件）
            if self.is_video_file:
                self.total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                self.fps = cap.get(cv2.CAP_PROP_FPS)
                print(f"[流处理器] 开始处理视频文件: {self.source}")
                print(f"  总帧数: {self.total_frames}, FPS: {self.fps}")

            detector = get_detector()

            while self.running:
                ret, frame = cap.read()
                if not ret:
                    if self.is_video_file:
                        print(f"[流处理器] 视频处理完成，共 {self.frame_count} 帧")
                        print(f"[流处理器] 检测到 {len(self.detected_anomalies)} 个异常")
                    else:
                        time.sleep(0.1)
                        continue
                    break

                self.frame_count += 1

                # 检测
                results = detector.detect(frame)

                # 处理检测到异常的情况（只处理 is_anomaly 为 True 的结果）
                if results:
                    for result in results:
                        if result.get('is_anomaly', False):
                            anomaly_info = {
                                'camera_id': self.camera_id,
                                'anomaly_type': result.get('label_cn', result.get('label', 'unknown')),
                                'confidence': result.get('confidence', 0),
                                'location': self.location,
                                'bbox': result.get('bbox', [])
                            }

                            # 视频文件添加帧号和时间戳
                            if self.is_video_file:
                                anomaly_info['frame_number'] = self.frame_count
                                anomaly_info['timestamp'] = self.frame_count / self.fps if self.fps > 0 else 0
                                self.detected_anomalies.append(anomaly_info)

                            if self.on_anomaly_callback:
                                self.on_anomaly_callback(frame, anomaly_info)

                # 绘制结果
                annotated_frame = detector.draw_results(frame, results)

                # 更新最新帧
                with self.lock:
                    self.latest_frame = annotated_frame
                    self.latest_results = results

                # 视频文件按原速播放，RTSP流按固定FPS
                if self.is_video_file:
                    if self.fps > 0:
                        time.sleep(1 / self.fps)
                    else:
                        time.sleep(0.033)
                else:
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
            stats = {
                'camera_id': self.camera_id,
                'source': self.source,
                'location': self.location,
                'running': self.running,
                'is_video_file': self.is_video_file,
                'detections_count': len(self.latest_results)
            }

            if self.is_video_file:
                stats.update({
                    'frame_count': self.frame_count,
                    'total_frames': self.total_frames,
                    'fps': self.fps,
                    'progress': round(self.frame_count / self.total_frames * 100, 2) if self.total_frames > 0 else 0
                })
            else:
                stats.update({
                    'rtsp_url': self.source
                })

            return stats

    def get_detected_anomalies(self) -> list:
        """
        获取检测到的异常（视频文件专用）

        Returns:
            异常列表
        """
        with self.lock:
            return self.detected_anomalies.copy()


class StreamService:
    """流服务类（单例）"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.streams: Dict[int, StreamProcessor] = {}
            cls._instance.lock = Lock()
        return cls._instance

    def start_stream(self, camera_id: int, source: str, location: str = None,
                    on_anomaly: Callable = None, is_video_file: bool = False) -> bool:
        """
        启动视频流

        Args:
            camera_id: 摄像头ID
            source: RTSP地址或视频文件路径
            location: 位置
            on_anomaly: 异常回调函数
            is_video_file: 是否为视频文件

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
            self._create_camera_record(camera_id, source, location, is_video_file)

            # 创建并启动处理器
            processor = StreamProcessor(camera_id, source, location, is_video_file)
            processor.on_anomaly_callback = on_anomaly
            success = processor.start()

            if success:
                self.streams[camera_id] = processor
                print(f"[流服务] 摄像头 {camera_id} {'视频文件' if is_video_file else '视频流'}已启动")
            else:
                print(f"[流服务] 摄像头 {camera_id} {'视频文件' if is_video_file else '视频流'}启动失败")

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

    def _create_camera_record(self, camera_id: int, source: str, location: str, is_video_file: bool):
        """创建摄像头记录"""
        try:
            camera = Camera.query.filter_by(camera_id=camera_id).first()
            if not camera:
                camera = Camera(
                    camera_id=camera_id,
                    rtsp_url=source if not is_video_file else f"file:{os.path.basename(source)}",
                    location=location,
                    status='running'
                )
                db.session.add(camera)
            else:
                camera.rtsp_url = source if not is_video_file else f"file:{os.path.basename(source)}"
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
