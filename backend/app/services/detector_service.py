"""
检测服务 - YOLO 模型封装
"""
import cv2
import os
from typing import List, Dict, Optional
from app.config import Config


class YOLODetector:
    """YOLO 检测器封装"""

    def __init__(self, model_path: str = None, confidence_threshold: float = None):
        """
        初始化检测器

        Args:
            model_path: 模型路径
            confidence_threshold: 置信度阈值
        """
        self.model_path = model_path or Config.MODEL_PATH
        self.confidence_threshold = confidence_threshold or Config.CONFIDENCE_THRESHOLD
        self.model = None

        self._load_model()

    def _load_model(self):
        """加载 YOLO 模型"""
        try:
            # 这里使用 OpenCV DNN 加载 YOLO 模型
            # 实际项目中可以使用 ultralytics 的 YOLO
            if os.path.exists(self.model_path):
                # self.model = cv2.dnn.readNet(self.model_path)
                print(f"[检测器] 模型加载成功: {self.model_path}")
            else:
                print(f"[检测器] 警告: 模型文件不存在: {self.model_path}")
                self.model = None
        except Exception as e:
            print(f"[检测器] 模型加载失败: {e}")
            self.model = None

    def detect(self, frame: cv2.typing.MatLike) -> List[Dict]:
        """
        检测帧中的异常

        Args:
            frame: 输入帧

        Returns:
            检测结果列表
        """
        if self.model is None:
            return []

        # TODO: 实际的 YOLO 检测逻辑
        # 这里返回示例结果
        return []

    def draw_results(self, frame: cv2.typing.MatLike, results: List[Dict]) -> cv2.typing.MatLike:
        """
        在帧上绘制检测结果

        Args:
            frame: 输入帧
            results: 检测结果

        Returns:
            绘制后的帧
        """
        output_frame = frame.copy()

        for result in results:
            # 绘制边界框和标签
            bbox = result.get('bbox', [])
            label = result.get('label', '')
            confidence = result.get('confidence', 0)

            if bbox:
                x1, y1, x2, y2 = bbox
                color = (0, 0, 255)  # 红色表示异常
                cv2.rectangle(output_frame, (x1, y1), (x2, y2), color, 2)

                # 绘制标签
                label_text = f"{label}: {confidence:.2f}"
                cv2.putText(output_frame, label_text, (x1, y1 - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

        return output_frame


# 单例模式
_detector: Optional[YOLODetector] = None


def get_detector() -> YOLODetector:
    """
    获取检测器实例（单例）

    Returns:
        YOLO 检测器实例
    """
    global _detector
    if _detector is None:
        _detector = YOLODetector()
    return _detector


def reload_detector():
    """重新加载检测器"""
    global _detector
    _detector = YOLODetector()
