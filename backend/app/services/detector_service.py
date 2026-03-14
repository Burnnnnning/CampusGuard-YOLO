"""
检测服务 - YOLO 模型封装
使用 ultralytics YOLO 进行检测
"""
import cv2
import os
import numpy as np
from typing import List, Dict, Optional
from app.config import Config


class YOLODetector:
    """YOLO 检测器封装 - 使用 ultralytics YOLO"""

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
            from ultralytics import YOLO
            import torch

            # 添加安全全局
            torch.serialization.add_safe_globals([torch.nn.modules.linear.Linear])

            if os.path.exists(self.model_path):
                # 加载 YOLO 模型
                self.model = YOLO(self.model_path)
                print(f"[检测器] 模型加载成功: {self.model_path}")
                print(f"[检测器] 模型类别: {self.model.names}")
            else:
                print(f"[检测器] 警告: 模型文件不存在: {self.model_path}")
                self.model = None
        except ImportError:
            print(f"[检测器] 错误: 请安装 ultralytics 库 (pip install ultralytics)")
            self.model = None
        except Exception as e:
            print(f"[检测器] 模型加载失败: {e}")
            self.model = None

    def detect(self, frame: np.ndarray) -> List[Dict]:
        """
        检测帧中的目标

        Args:
            frame: 输入帧 (BGR格式)

        Returns:
            检测结果列表，每个元素包含:
                - label: 类别名称
                - confidence: 置信度
                - bbox: 边界框 [x1, y1, x2, y2]
                - is_anomaly: 是否为异常行为
        """
        if self.model is None:
            return []

        try:
            # 执行推理
            results = self.model.predict(frame, conf=self.confidence_threshold, verbose=False)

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
                    is_anomaly = class_name in Config.ANOMALY_CLASSES

                    # 获取中文标签
                    label_cn = Config.MODEL_CLASSES.get(class_name, class_name)

                    detections.append({
                        'label': class_name,           # 原始类别名称 (fall down, stand person)
                        'label_cn': label_cn,          # 中文标签 (摔倒, 站立人员)
                        'confidence': round(confidence, 3),
                        'bbox': [int(x1), int(y1), int(x2), int(y2)],
                        'is_anomaly': is_anomaly
                    })

            return detections

        except Exception as e:
            print(f"[检测器] 检测过程出错: {e}")
            return []

    def draw_results(self, frame: np.ndarray, results: List[Dict]) -> np.ndarray:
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
            # 获取检测信息
            bbox = result.get('bbox', [])
            label_cn = result.get('label_cn', result.get('label', ''))
            confidence = result.get('confidence', 0)
            is_anomaly = result.get('is_anomaly', False)

            if bbox:
                x1, y1, x2, y2 = bbox

                # 异常用红色，正常用绿色
                color = (0, 0, 255) if is_anomaly else (0, 255, 0)

                # 绘制边界框
                cv2.rectangle(output_frame, (x1, y1), (x2, y2), color, 2)

                # 绘制标签
                label_text = f"{label_cn}: {confidence:.3f}"
                if is_anomaly:
                    label_text = f"[异常] {label_text}"

                # 计算标签位置
                label_y = y1 - 10 if y1 > 30 else y1 + 30

                # 绘制标签背景
                (label_width, label_height), baseline = cv2.getTextSize(
                    label_text, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2
                )
                cv2.rectangle(
                    output_frame,
                    (x1, label_y - label_height - baseline),
                    (x1 + label_width, label_y + baseline),
                    color,
                    -1
                )

                # 绘制标签文字
                cv2.putText(
                    output_frame,
                    label_text,
                    (x1, label_y),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (255, 255, 255),
                    2
                )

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


def get_model_classes() -> Dict[str, str]:
    """
    获取模型的所有类别

    Returns:
        类别字典 {英文名称: 中文名称}
    """
    return Config.MODEL_CLASSES


def get_anomaly_classes() -> Dict[str, str]:
    """
    获取异常类别

    Returns:
        异常类别字典 {英文名称: 中文名称}
    """
    return Config.ANOMALY_CLASSES


def get_normal_classes() -> Dict[str, str]:
    """
    获取正常类别

    Returns:
        正常类别字典 {英文名称: 中文名称}
    """
    return Config.NORMAL_CLASSES
