# -*- coding: utf-8 -*-
"""
人群聚集检测服务 - 基于DBSCAN聚类算法
实现人群聚集检测和时间平滑机制
"""
import numpy as np
from sklearn.cluster import DBSCAN
from typing import List, Dict, Tuple
import time
import logging
import threading

from app.config import Config

logger = logging.getLogger(__name__)


def get_foot_position(bbox: List[int]) -> Tuple[int, int]:
    """
    从边界框提取底边中心点坐标（脚部位置）

    Args:
        bbox: 边界框 [x1, y1, x2, y2]
        [x1, y1, x2, y2] 是目标检测中的标准边界框格式：
        - x1: 框的左上角 x 坐标 (left)
        - y1: 框的左上角 y 坐标 (top)
        - x2: 框的右下角 x 坐标 (right)
        - y2: 框的右下角 y 坐标 (bottom)
    Returns:
        底边中心点坐标 (x, y)
    """
    x1, y1, x2, y2 = bbox
    center_x = (x1 + x2) // 2
    bottom_y = y2  # 底边中心点
    return (center_x, bottom_y)


class CrowdTracker:
    """
    跟踪每个摄像头的人群聚集状态
    实现时间平滑机制，避免短暂聚集误报
    """

    def __init__(self, duration_threshold: float = 3.0):
        """
        初始化人群跟踪器

        Args:
            duration_threshold: 持续时间阈值（秒）
        """
        self.duration_threshold = duration_threshold
        # 结构: {camera_id: {cluster_signature: {'start_time', 'last_update', 'count', 'bbox', 'positions', 'alerted'}}}
        self.crowd_states: Dict[int, Dict[str, dict]] = {}
        self.lock = threading.Lock()
        self.bbox_smoothing_factor = 0.4  # 边界框平滑系数，增大以更快响应人群变化
        self.expired_threshold = 3.0  # 聚集状态过期时间（秒）

    def _generate_cluster_signature(self, positions: List[Tuple[int, int]]) -> str:
        """
        生成聚类的唯一标识（基于位置的中心点）

        Args:
            positions: 聚类中的人员位置列表

        Returns:
            聚类签名
        """
        if not positions:
            return ""

        # 计算聚类中心
        positions_array = np.array(positions)
        center = np.mean(positions_array, axis=0)
        # 使用网格化中心坐标作为签名，允许小范围移动但避免过大导致误合并
        grid_size = 100
        grid_center = (int(center[0] // grid_size), int(center[1] // grid_size))
        return f"{grid_center[0]}_{grid_center[1]}"

    def update(self, camera_id: int, clusters: List[Dict]) -> List[Dict]:
        """
        更新聚集状态，返回需要报警的群体

        Args:
            camera_id: 摄像头ID
            clusters: 当前帧检测到的聚类列表，每个聚类包含:
                      {'positions': [...], 'count': int, 'bbox': [x1,y1,x2,y2]}

        Returns:
            需要报警的聚类列表
        """
        current_time = time.time()
        alerts = []

        with self.lock:
            # 初始化该摄像头的状态
            if camera_id not in self.crowd_states:
                self.crowd_states[camera_id] = {}

            # 获取该摄像头的状态字典
            state = self.crowd_states[camera_id]
            
            # 当前帧检测到的聚类签名
            current_signatures = set()

            for cluster in clusters:
                if cluster['count'] < Config.CROWD_MIN_SAMPLES:
                    continue

                signature = self._generate_cluster_signature(cluster['positions'])
                current_signatures.add(signature)

                if signature in state:
                    # 已存在的聚集，更新计数
                    state[signature]['count'] = cluster['count']
                    state[signature]['last_update'] = current_time
                    # 平滑更新边界框
                    old_bbox = state[signature]['bbox']
                    new_bbox = cluster['bbox']
                    smoothed_bbox = [
                        int(old_bbox[i] * (1 - self.bbox_smoothing_factor) + new_bbox[i] * self.bbox_smoothing_factor)
                        for i in range(4)
                    ]
                    state[signature]['bbox'] = smoothed_bbox

                    # 检查持续时长
                    duration = current_time - state[signature]['start_time']
                    if duration >= self.duration_threshold and not state[signature].get('alerted', False):
                        state[signature]['alerted'] = True
                        alerts.append({
                            'count': cluster['count'],
                            'duration': duration,
                            'bbox': state[signature]['bbox'],
                            'positions': cluster['positions'],
                            'signature': signature
                        })
                        logger.info(f"摄像头 {camera_id} 检测到人群聚集: {cluster['count']}人, 持续{duration:.1f}秒")
                else:
                    # 新出现的聚集
                    state[signature] = {
                        'start_time': current_time,
                        'last_update': current_time,
                        'count': cluster['count'],
                        'bbox': cluster['bbox'],
                        'positions': cluster['positions'],
                        'alerted': False
                    }

            # 清理过期的聚集状态
            expired = []
            for sig in state:
                if sig not in current_signatures:
                    if current_time - state[sig]['last_update'] > self.expired_threshold:
                        expired.append(sig)

            for sig in expired:
                del state[sig]

        return alerts

    def reset(self, camera_id: int = None):
        """
        重置聚集状态

        Args:
            camera_id: 摄像头ID，如果为None则重置所有
        """
        with self.lock:
            if camera_id is None:
                self.crowd_states.clear()
            elif camera_id in self.crowd_states:
                del self.crowd_states[camera_id]


class CrowdDetectionService:
    """人群聚集检测服务"""

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        """单例模式"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """初始化人群聚集检测服务"""
        if not hasattr(self, 'tracker'):
            self.eps = Config.CROWD_EPS
            self.min_samples = Config.CROWD_MIN_SAMPLES
            self.tracker = CrowdTracker(Config.CROWD_DURATION_THRESHOLD)
            self.last_alert_time = {}  # {(camera_id, signature): last_time}
            self.cooldown = Config.CROWD_COOLDOWN
            logger.info(f"人群聚集检测服务初始化: eps={self.eps}, min_samples={self.min_samples}")

    def detect_crowds(self, detections: List[Dict], frame_shape: Tuple[int, int, int]) -> List[Dict]:
        """
        从检测结果中检测人群聚集

        Args:
            detections: YOLO检测结果列表
            frame_shape: 帧形状 (height, width, channels)

        Returns:
            检测到的聚类列表
        """
        if not detections:
            return []

        # 提取所有人员的位置坐标
        positions = []
        bboxes = []
        for det in detections:
            # 只考虑人员（摔倒和站立都是人）
            if det['class_name'] in ['fall down', 'stand person']:
                pos = get_foot_position(det['bbox'])
                positions.append(pos)
                bboxes.append(det['bbox'])

        if len(positions) < self.min_samples:
            return []

        # 使用DBSCAN聚类
        positions_array = np.array(positions)
        clustering = DBSCAN(
            eps=self.eps,
            min_samples=self.min_samples,
            metric='euclidean'
        ).fit(positions_array)

        labels = clustering.labels_

        # 统计每个聚类
        clusters = []
        unique_labels = set(labels) - {-1}  # 排除噪声点

        for label in unique_labels:
            cluster_indices = np.where(labels == label)[0]
            cluster_positions = [positions[i] for i in cluster_indices]
            cluster_bboxes = [bboxes[i] for i in cluster_indices]

            # 计算聚类的包围框（基于人员高度动态计算）
            all_x = [p[0] for p in cluster_positions]
            all_y = [p[1] for p in cluster_positions]

            # 基于人员检测框的平均高度动态计算Y轴偏移
            avg_height = np.mean([bbox[3] - bbox[1] for bbox in cluster_bboxes])
            y_padding = int(avg_height * Config.CROWD_Y_PADDING_RATIO)

            x_margin = Config.CROWD_X_MARGIN
            bottom_margin = Config.CROWD_BOTTOM_MARGIN

            cluster_bbox = [
                min(all_x) - x_margin,
                min(all_y) - y_padding,
                max(all_x) + x_margin,
                max(all_y) + bottom_margin
            ]

            frame_h, frame_w = frame_shape[0], frame_shape[1]
            if frame_h > 0 and frame_w > 0:
                cluster_bbox = [
                    max(0, min(cluster_bbox[0], frame_w - 1)),
                    max(0, min(cluster_bbox[1], frame_h - 1)),
                    max(0, min(cluster_bbox[2], frame_w - 1)),
                    max(0, min(cluster_bbox[3], frame_h - 1)),
                ]

            clusters.append({
                'label': int(label),
                'count': len(cluster_indices),
                'positions': cluster_positions,
                'bboxes': cluster_bboxes,
                'bbox': cluster_bbox
            })

        return clusters

    def detect_crowd_from_detections(
        self,
        camera_id: int,
        detections: List[Dict],
        frame_shape: Tuple[int, int, int]
    ) -> List[Dict]:
        """
        从检测结果中检测人群聚集并返回需要报警的事件

        Args:
            camera_id: 摄像头ID
            detections: YOLO检测结果列表
            frame_shape: 帧形状

        Returns:
            需要报警的事件列表
        """
        if not Config.CROWD_DETECTION_ENABLED:
            return []

        # 检测聚类
        clusters = self.detect_crowds(detections, frame_shape)

        # 更新跟踪器，获取需要报警的聚类
        alerts = self.tracker.update(camera_id, clusters)

        # 应用冷却机制
        current_time = time.time()
        events = []

        for alert in alerts:
            event_key = (camera_id, alert['signature'])
            last_time = self.last_alert_time.get(event_key, 0)

            if current_time - last_time >= self.cooldown:
                self.last_alert_time[event_key] = current_time

                # 构建事件数据（兼容现有事件格式）
                event = {
                    'bbox': alert['bbox'],
                    'class_name': 'crowd_gathering',
                    'class_name_cn': '人群聚集',
                    'confidence': min(1.0, alert['count'] / 10.0),
                    'is_anomaly': True,
                    'crowd_count': alert['count'],
                    'duration': alert['duration'],
                    'positions': alert['positions']
                }
                events.append(event)

        return events

    def get_cluster_visualization_data(
        self,
        detections: List[Dict]
    ) -> Tuple[List[Tuple[int, int]], List[List[int]], List[int]]:
        """
        获取聚类可视化数据

        Args:
            detections: YOLO检测结果列表

        Returns:
            (positions, cluster_bboxes, labels) 位置、聚类边界框、标签
        """
        clusters = self.detect_crowds(detections, (0, 0, 0))

        all_positions = []
        all_bboxes = []
        all_labels = []

        for cluster in clusters:
            all_positions.extend(cluster['positions'])
            all_bboxes.extend(cluster['bboxes'])
            all_labels.extend([cluster['label']] * len(cluster['positions']))

        return all_positions, all_bboxes, all_labels

    def get_active_crowds(self, camera_id: int) -> List[Dict]:
        """
        获取当前活跃的人群聚集（已报警且未解除）

        Args:
            camera_id: 摄像头ID

        Returns:
            活跃人群聚集列表，每个元素包含 bbox, count, positions, signature
        """
        with self.tracker.lock:
            if camera_id not in self.tracker.crowd_states:
                return []

            active_crowds = []
            current_time = time.time()

            for signature, state in self.tracker.crowd_states[camera_id].items():
                if state.get('alerted', False) and state.get('count', 0) >= Config.CROWD_MIN_SAMPLES:
                    if current_time - state['last_update'] <= self.tracker.expired_threshold:
                        active_crowds.append({
                            'bbox': state['bbox'],
                            'count': state['count'],
                            'positions': state['positions'],
                            'signature': signature
                        })

            return active_crowds

    def update_params(self, eps: float = None, min_samples: int = None, duration_threshold: float = None):
        """
        更新检测参数

        Args:
            eps: 邻域半径
            min_samples: 最少人数
            duration_threshold: 持续时间阈值
        """
        if eps is not None:
            self.eps = eps
        if min_samples is not None:
            self.min_samples = min_samples
        if duration_threshold is not None:
            self.tracker.duration_threshold = duration_threshold

        logger.info(f"人群聚集检测参数更新: eps={self.eps}, min_samples={self.min_samples}")


# 全局人群聚集检测服务实例
crowd_service = CrowdDetectionService()
