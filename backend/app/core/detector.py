"""
YOLO检测器 - 核心检测模块
负责加载模型、执行推理、解析结果
"""
import cv2
import numpy as np
from app.config import MODEL_PATH, CONFIDENCE_THRESHOLD, ANOMALY_CLASSES


class YOLODetector:
    """YOLO目标检测器"""

    def __init__(self):
        """初始化检测器，加载模型"""
        self.model = None
        self._load_model()

    def _load_model(self):
        """加载YOLO模型"""
        try:
            from ultralytics import YOLO
            self.model = YOLO(MODEL_PATH)
            print(f"[检测器] 模型加载成功: {MODEL_PATH}")
        except ImportError:
            raise ImportError("请安装ultralytics: pip install ultralytics")

    def detect(self, frame: np.ndarray) -> list:
        """
        对单帧图像进行检测

        Args:
            frame: 输入图像 (BGR格式, HxWxC)

        Returns:
            检测结果列表, 每个元素包含:
                - class_name: 类别名称
                - confidence: 置信度
                - bbox: 边界框 [x1, y1, x2, y2]
                - is_anomaly: 是否为异常行为
        """
        if self.model is None:
            return []

        # 执行推理
        results = self.model.predict(frame, conf=CONFIDENCE_THRESHOLD, verbose=False)

        detections = []
        for result in results:
            boxes = result.boxes
            for box in boxes:
                # 获取边界框坐标
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()

                # 获取置信度
                confidence = float(box.conf[0].cpu().numpy())

                # 获取类别ID和名称
                class_id = int(box.cls[0].cpu().numpy())
                class_name = self.model.names[class_id]

                # 判断是否为异常行为
                is_anomaly = class_name.lower() in ANOMALY_CLASSES

                detections.append({
                    'class_name': class_name,
                    'anomaly_type': ANOMALY_CLASSES.get(class_name.lower(), class_name),
                    'confidence': round(confidence, 3),
                    'bbox': [int(x1), int(y1), int(x2), int(y2)],
                    'is_anomaly': is_anomaly
                })

        return detections

    def draw_results(self, frame: np.ndarray, detections: list) -> np.ndarray:
        """
        在图像上绘制检测结果

        Args:
            frame: 输入图像
            detections: 检测结果列表

        Returns:
            绘制后的图像
        """
        frame_copy = frame.copy()

        for det in detections:
            x1, y1, x2, y2 = det['bbox']
            is_anomaly = det['is_anomaly']

            # 异常用红色，正常用绿色
            color = (0, 0, 255) if is_anomaly else (0, 255, 0)

            # 绘制边界框
            cv2.rectangle(frame_copy, (x1, y1), (x2, y2), color, 2)

            # 绘制标签
            label = f"{det['anomaly_type']}: {det['confidence']}"
            if is_anomaly:
                label = f"[异常] {label}"

            cv2.putText(
                frame_copy,
                label,
                (x1, y1 - 10 if y1 > 20 else y1 + 20),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 255),
                2
            )

        return frame_copy


# 全局检测器实例
_detector = None


def get_detector() -> YOLODetector:
    """获取检测器实例（单例）"""
    global _detector
    if _detector is None:
        _detector = YOLODetector()
    return _detector
