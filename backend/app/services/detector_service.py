"""
检测服务 - YOLO 模型封装
使用 ultralytics YOLO 进行检测
"""
import cv2
import numpy as np
from ultralytics import YOLO
from typing import List, Dict, Tuple, Optional
import threading
import logging
import torch
import torch.serialization
from PIL import Image, ImageDraw, ImageFont
import os
import time

from app.config import Config
from app.services.crowd_service import crowd_service

logger = logging.getLogger(__name__)


class DetectorService:
    """异常行为智能检测服务"""

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        """单例模式 - 确保全局只有一个检测器实例"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """初始化检测服务"""
        if not hasattr(self, 'model'):
            self.model = None
            self.confidence_threshold = Config.CONFIDENCE_THRESHOLD
            self.crowd_confidence_threshold = Config.CROWD_CONFIDENCE_THRESHOLD
            self.fall_down_confidence_threshold = Config.FALL_DOWN_CONFIDENCE_THRESHOLD
            self.anomaly_classes = Config.ANOMALY_CLASSES
            self.model_classes = Config.MODEL_CLASSES
            self.device = Config.DEVICE
            self.use_gpu = Config.USE_GPU
            self.font = None
            self._load_model()
            self._load_font()

    def _load_model(self):
        """加载 YOLO 模型"""
        try:
            original_load = torch.load
            
            def safe_load(*args, **kwargs):
                if 'weights_only' not in kwargs:
                    kwargs['weights_only'] = False
                return original_load(*args, **kwargs)
            
            torch.load = safe_load
            
            self.model = YOLO(Config.MODEL_PATH)
            
            if self.use_gpu:
                self.model.to(self.device)
                self.model.fuse()
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
                logger.info(f"YOLO 模型已加载到 GPU: {self.device}")
            else:
                logger.warning("CUDA 不可用，模型将使用 CPU 运行")
            
            logger.info(f"YOLO 模型加载成功: {Config.MODEL_PATH}")
            logger.info(f"计算设备: {self.device}")
            
            torch.load = original_load
        except Exception as e:
            torch.load = original_load
            logger.error(f"YOLO 模型加载失败: {e}")
            raise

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

    def detect(self, frame: np.ndarray) -> List[Dict]:
        """
        对单帧图像进行异常检测

        Args:
            frame: 输入图像帧 (numpy array)

        Returns:
            检测结果列表，每个元素包含:
            - bbox: [x1, y1, x2, y2] 边界框坐标
            - class_name: 类别名称
            - class_name_cn: 中文类别名称
            - confidence: 置信度
            - is_anomaly: 是否为异常行为
        """
        if self.model is None:
            logger.warning("模型未加载")
            return []

        try:
            logger.debug(f"检测设备: {self.device}, GPU加速: {self.use_gpu}, 帧形状: {frame.shape}")
            start_time = time.time()
            results = self.model.predict(
                frame,
                conf=self.confidence_threshold,
                device=self.device,
                verbose=False,
                half=self.use_gpu,
                augment=True,       # 开启TTA测试时增强，提升小目标检测
                max_det=100,        # 提高最大检测数量
                iou=0.5,            # NMS阈值
            )
            inference_time = time.time() - start_time
            logger.debug(f"YOLO推理时间: {inference_time:.3f}秒, 检测到 {len(results[0].boxes) if results and results[0].boxes else 0} 个对象")

            detections = []
            for result in results:
                for box in result.boxes:
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    class_idx = int(box.cls[0])
                    class_name = result.names[class_idx]
                    confidence = float(box.conf[0])

                    if class_name == 'fall down':
                        confidence_threshold = self.fall_down_confidence_threshold
                    else:
                        confidence_threshold = self.confidence_threshold

                    if confidence < confidence_threshold:
                        continue

                    is_anomaly = class_name in self.anomaly_classes

                    detections.append({
                        'bbox': [int(x1), int(y1), int(x2), int(y2)],
                        'class_name': class_name,
                        'class_name_cn': self.model_classes.get(class_name, class_name),
                        'confidence': confidence,
                        'is_anomaly': is_anomaly
                    })

            return detections

        except Exception as e:
            logger.error(f"检测过程中出错: {e}")
            return []

    def detect_with_tracking(
        self,
        frame: np.ndarray,
        camera_id: int = 0
    ) -> List[Dict]:
        """
        对单帧图像进行检测

        Args:
            frame: 输入图像帧
            camera_id: 摄像头ID，用于区分不同视频流

        Returns:
            检测结果列表
        """
        detections = self.detect(frame)

        for obj in detections:
            obj['class_name_cn'] = self.model_classes.get(obj['class_name'], obj['class_name'])

        return detections

    def detect_stream(self, rtsp_url: str, callback_func, stop_event: threading.Event):
        """
        对 RTSP 视频流进行实时检测

        Args:
            rtsp_url: RTSP 流地址
            callback_func: 回调函数，接收检测结果
            stop_event: 停止事件，用于终止检测
        """
        cap = cv2.VideoCapture(rtsp_url)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # 减少缓冲延迟

        if not cap.isOpened():
            logger.error(f"无法打开视频流: {rtsp_url}")
            return

        try:
            while not stop_event.is_set():
                ret, frame = cap.read()
                if not ret:
                    logger.warning(f"读取帧失败: {rtsp_url}")
                    break

                # 执行检测
                detections = self.detect(frame)

                # 调用回调函数处理检测结果
                if detections:
                    callback_func(frame, detections)

                # 控制帧率
                cv2.waitKey(1)

        except Exception as e:
            logger.error(f"视频流检测过程中出错: {e}")
        finally:
            cap.release()
            logger.info(f"视频流检测已停止: {rtsp_url}")

    def detect_video_file(self, video_path: str, callback_func):
        """
        对本地视频文件进行检测

        Args:
            video_path: 视频文件路径
            callback_func: 回调函数，接收检测结果
        """
        cap = cv2.VideoCapture(video_path)

        if not cap.isOpened():
            logger.error(f"无法打开视频文件: {video_path}")
            return False

        frame_count = 0
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                # 执行检测
                detections = self.detect(frame)

                # 调用回调函数处理检测结果
                if detections:
                    callback_func(frame, detections, frame_count)

                frame_count += 1

            return True

        except Exception as e:
            logger.error(f"视频文件检测过程中出错: {e}")
            return False
        finally:
            cap.release()

    def draw_detections(self, frame: np.ndarray, detections: List[Dict]) -> np.ndarray:
        """
        在图像上绘制检测结果

        Args:
            frame: 原始图像
            detections: 检测结果列表

        Returns:
            绘制了检测框的图像
        """
        if len(detections) == 0:
            return frame

        # 检查是否有人群聚集事件
        has_crowd_event = any(d.get('class_name') == 'crowd_gathering' for d in detections)

        # 获取聚类可视化数据
        positions, cluster_bboxes, labels = [], [], []
        if has_crowd_event and Config.CROWD_DETECTION_ENABLED:
            positions, cluster_bboxes, labels = crowd_service.get_cluster_visualization_data(
                [d for d in detections if d.get('class_name') != 'crowd_gathering']
            )

        if self.font is None:
            annotated_frame = frame.copy()
            for detection in detections:
                bbox = detection['bbox']
                class_name_cn = detection['class_name_cn']
                confidence = detection['confidence']
                is_anomaly = detection['is_anomaly']
                color = (0, 0, 255) if is_anomaly else (0, 255, 0)
                cv2.rectangle(annotated_frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), color, 2)
                label = f"{class_name_cn}: {confidence:.2f}"
                cv2.putText(annotated_frame, label, (bbox[0], bbox[1] - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
            return annotated_frame

        annotated_frame = frame.copy()

        # 绘制聚类中心点（人群聚集可视化）
        if positions and len(positions) > 1:
            # 按标签分组
            clusters = {}
            for i, label in enumerate(labels):
                if label not in clusters:
                    clusters[label] = []
                clusters[label].append(positions[i])

            # 绘制每个聚类的中心点
            for label, cluster_positions in clusters.items():
                if len(cluster_positions) > 1:
                    # 绘制聚类中心
                    center_x = int(np.mean([p[0] for p in cluster_positions]))
                    center_y = int(np.mean([p[1] for p in cluster_positions]))
                    cv2.circle(annotated_frame, (center_x, center_y), 8, (0, 165, 255), -1)

        for detection in detections:
            bbox = detection['bbox']
            class_name_cn = detection['class_name_cn']
            confidence = detection['confidence']
            is_anomaly = detection['is_anomaly']

            # 人群聚集使用橙色，摔倒使用红色，正常使用绿色
            if detection.get('class_name') == 'crowd_gathering':
                color = (0, 165, 255)  # 橙色 (BGR)
            elif is_anomaly:
                color = (0, 0, 255)  # 红色
            else:
                color = (0, 255, 0)  # 绿色

            cv2.rectangle(annotated_frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), color, 2)

        pil_image = Image.fromarray(cv2.cvtColor(annotated_frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil_image)

        for detection in detections:
            bbox = detection['bbox']
            class_name_cn = detection['class_name_cn']
            confidence = detection['confidence']
            is_anomaly = detection['is_anomaly']
            track_id = detection.get('track_id')

            # 人群聚集使用橙色
            if detection.get('class_name') == 'crowd_gathering':
                color_rgb = (255, 165, 0)  # 橙色 (RGB)
                crowd_count = detection.get('crowd_count', 0)
                label = f"{class_name_cn}: {crowd_count}人"
            elif is_anomaly:
                color_rgb = (255, 0, 0)
                label = f"[{track_id}] {class_name_cn}: {confidence:.2f}" if track_id is not None else f"{class_name_cn}: {confidence:.2f}"
            else:
                color_rgb = (0, 255, 0)
                label = f"[{track_id}] {class_name_cn}: {confidence:.2f}" if track_id is not None else f"{class_name_cn}: {confidence:.2f}"

            text_position = (bbox[0], max(0, bbox[1] - 25))
            draw.text(text_position, label, font=self.font, fill=color_rgb)

        annotated_frame = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)

        return annotated_frame

    def set_confidence_threshold(self, threshold: float):
        """
        设置置信度阈值

        Args:
            threshold: 置信度阈值 (0-1)
        """
        if 0 <= threshold <= 1:
            self.confidence_threshold = threshold
            logger.info(f"置信度阈值已设置为: {threshold}")
        else:
            logger.warning(f"无效的置信度阈值: {threshold}")


# 全局检测器实例
detector = DetectorService()
