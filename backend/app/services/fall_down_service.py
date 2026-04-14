"""
摔倒延迟告警服务 - 实现摔倒状态跟踪和延迟告警机制
减少误判，只在摔倒状态持续超过阈值时间后才触发告警
"""
import time
import threading
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime

from app.config import Config

logger = logging.getLogger(__name__)


@dataclass
class FallDownState:
    """摔倒状态跟踪数据结构"""
    bbox: List[int]
    first_detected_time: float
    last_detected_time: float
    confidence_sum: float = 0.0
    detection_count: int = 0
    is_confirmed: bool = False
    alert_sent: bool = False
    signature: str = ""
    
    @property
    def duration(self) -> float:
        """获取持续时间（秒）"""
        return self.last_detected_time - self.first_detected_time
    
    @property
    def avg_confidence(self) -> float:
        """获取平均置信度"""
        if self.detection_count == 0:
            return 0.0
        return self.confidence_sum / self.detection_count


class FallDownService:
    """摔倒延迟告警服务 - 单例模式"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, 'initialized'):
            self.initialized = True
            self.fall_down_states: Dict[int, Dict[str, FallDownState]] = {}
            self.states_lock = threading.Lock()
            self.last_alert_time: Dict[int, float] = {}
            self.enabled = Config.FALL_DOWN_DELAY_ENABLED
            self.delay_threshold = Config.FALL_DOWN_DELAY_THRESHOLD
            self.cooldown = Config.FALL_DOWN_COOLDOWN
            self.iou_threshold = Config.FALL_DOWN_IOU_THRESHOLD
            logger.info(f"摔倒延迟告警服务初始化: 延迟阈值={self.delay_threshold}秒, 冷却时间={self.cooldown}秒")
    
    def _calculate_iou(self, bbox1: List[int], bbox2: List[int]) -> float:
        """计算两个边界框的IoU"""
        x1_1, y1_1, x2_1, y2_1 = bbox1
        x1_2, y1_2, x2_2, y2_2 = bbox2
        
        xi1 = max(x1_1, x1_2)
        yi1 = max(y1_1, y1_2)
        xi2 = min(x2_1, x2_2)
        yi2 = min(y2_1, y2_2)
        
        inter_width = max(0, xi2 - xi1)
        inter_height = max(0, yi2 - yi1)
        inter_area = inter_width * inter_height
        
        bbox1_area = (x2_1 - x1_1) * (y2_1 - y1_1)
        bbox2_area = (x2_2 - x1_2) * (y2_2 - y1_2)
        
        union_area = bbox1_area + bbox2_area - inter_area
        
        if union_area == 0:
            return 0.0
        
        return inter_area / union_area
    
    def _generate_signature(self, bbox: List[int]) -> str:
        """生成位置签名，用于标识同一位置的摔倒"""
        x1, y1, x2, y2 = bbox
        center_x = (x1 + x2) // 2
        center_y = (y1 + y2) // 2
        grid_size = 50
        grid_x = center_x // grid_size
        grid_y = center_y // grid_size
        return f"{grid_x}_{grid_y}"
    
    def _find_matching_state(self, camera_id: int, bbox: List[int]) -> Optional[str]:
        """查找与给定bbox匹配的摔倒状态"""
        if camera_id not in self.fall_down_states:
            return None
        
        best_signature = None
        best_iou = 0.0
        
        for signature, state in self.fall_down_states[camera_id].items():
            iou = self._calculate_iou(bbox, state.bbox)
            if iou > self.iou_threshold and iou > best_iou:
                best_iou = iou
                best_signature = signature
        
        return best_signature
    
    def process_fall_down_detection(
        self, 
        camera_id: int, 
        detections: List[Dict]
    ) -> Tuple[List[Dict], List[Dict]]:
        """
        处理摔倒检测结果，实现延迟告警机制
        
        Args:
            camera_id: 摄像头ID
            detections: 所有检测结果列表
            
        Returns:
            Tuple[List[Dict], List[Dict]]: 
                - 待触发告警的摔倒事件列表
                - 当前帧中所有摔倒检测（包含延迟状态信息）
        """
        if not self.enabled:
            fall_down_detections = [d for d in detections if d.get('class_name') == 'fall down']
            return fall_down_detections, fall_down_detections
        
        current_time = time.time()
        fall_down_detections = [d for d in detections if d.get('class_name') == 'fall down']
        stand_detections = [d for d in detections if d.get('class_name') == 'stand person']
        
        alerts_to_trigger = []
        updated_fall_downs = []
        
        with self.states_lock:
            if camera_id not in self.fall_down_states:
                self.fall_down_states[camera_id] = {}
            
            current_frame_signatures = set()
            
            for detection in fall_down_detections:
                bbox = detection['bbox']
                confidence = detection['confidence']
                signature = self._generate_signature(bbox)
                
                matching_sig = self._find_matching_state(camera_id, bbox)
                
                if matching_sig:
                    state = self.fall_down_states[camera_id][matching_sig]
                    state.last_detected_time = current_time
                    state.confidence_sum += confidence
                    state.detection_count += 1
                    state.bbox = bbox
                    current_frame_signatures.add(matching_sig)
                    
                    updated_detection = detection.copy()
                    updated_detection['fall_down_state'] = 'continuing'
                    updated_detection['fall_down_duration'] = state.duration
                    updated_detection['fall_down_avg_confidence'] = state.avg_confidence
                    updated_detection['fall_down_is_confirmed'] = state.is_confirmed
                    updated_fall_downs.append(updated_detection)
                    
                    if not state.is_confirmed and state.duration >= self.delay_threshold:
                        state.is_confirmed = True
                        logger.info(f"摄像头{camera_id} 摔倒状态确认: 持续时间={state.duration:.1f}秒, 平均置信度={state.avg_confidence:.2f}")
                    
                    if state.is_confirmed and not state.alert_sent:
                        last_alert = self.last_alert_time.get(camera_id, 0)
                        if current_time - last_alert >= self.cooldown:
                            state.alert_sent = True
                            self.last_alert_time[camera_id] = current_time
                            
                            alert_detection = detection.copy()
                            alert_detection['fall_down_duration'] = state.duration
                            alert_detection['fall_down_avg_confidence'] = state.avg_confidence
                            alerts_to_trigger.append(alert_detection)
                            logger.info(f"摄像头{camera_id} 触发摔倒告警: 持续时间={state.duration:.1f}秒")
                else:
                    new_state = FallDownState(
                        bbox=bbox,
                        first_detected_time=current_time,
                        last_detected_time=current_time,
                        confidence_sum=confidence,
                        detection_count=1,
                        signature=signature
                    )
                    self.fall_down_states[camera_id][signature] = new_state
                    current_frame_signatures.add(signature)
                    
                    updated_detection = detection.copy()
                    updated_detection['fall_down_state'] = 'new'
                    updated_detection['fall_down_duration'] = 0.0
                    updated_detection['fall_down_avg_confidence'] = confidence
                    updated_detection['fall_down_is_confirmed'] = False
                    updated_fall_downs.append(updated_detection)
                    
                    logger.debug(f"摄像头{camera_id} 检测到新的疑似摔倒: 位置={signature}, 置信度={confidence:.2f}")
            
            for stand_detection in stand_detections:
                stand_bbox = stand_detection['bbox']
                signatures_to_remove = []
                
                for signature, state in self.fall_down_states[camera_id].items():
                    iou = self._calculate_iou(stand_bbox, state.bbox)
                    if iou > self.iou_threshold:
                        if not state.is_confirmed:
                            logger.info(f"摄像头{camera_id} 摔倒状态恢复正常: 位置={signature}, 持续时间={state.duration:.1f}秒, 告警已取消")
                        else:
                            logger.info(f"摄像头{camera_id} 已确认的摔倒状态恢复正常: 位置={signature}")
                        signatures_to_remove.append(signature)
                
                for sig in signatures_to_remove:
                    del self.fall_down_states[camera_id][sig]
            
            expired_signatures = []
            for signature, state in self.fall_down_states[camera_id].items():
                if current_time - state.last_detected_time > 2.0:
                    expired_signatures.append(signature)
            
            for sig in expired_signatures:
                state = self.fall_down_states[camera_id][sig]
                if not state.is_confirmed:
                    logger.info(f"摄像头{camera_id} 摔倒状态超时清除: 位置={sig}, 持续时间={state.duration:.1f}秒")
                del self.fall_down_states[camera_id][sig]
        
        return alerts_to_trigger, updated_fall_downs
    
    def get_active_fall_downs(self, camera_id: int) -> List[Dict]:
        """
        获取当前活跃的摔倒状态（用于可视化）
        
        Args:
            camera_id: 摄像头ID
            
        Returns:
            活跃的摔倒状态列表
        """
        with self.states_lock:
            if camera_id not in self.fall_down_states:
                return []
            
            current_time = time.time()
            active_fall_downs = []
            
            for signature, state in self.fall_down_states[camera_id].items():
                if current_time - state.last_detected_time <= 2.0:
                    active_fall_downs.append({
                        'bbox': state.bbox,
                        'duration': state.duration,
                        'avg_confidence': state.avg_confidence,
                        'is_confirmed': state.is_confirmed,
                        'signature': signature
                    })
            
            return active_fall_downs
    
    def clear_camera_states(self, camera_id: int):
        """清除指定摄像头的所有摔倒状态"""
        with self.states_lock:
            if camera_id in self.fall_down_states:
                del self.fall_down_states[camera_id]
            if camera_id in self.last_alert_time:
                del self.last_alert_time[camera_id]
            logger.info(f"已清除摄像头{camera_id}的所有摔倒状态")
    
    def update_config(self):
        """更新配置参数"""
        self.enabled = Config.FALL_DOWN_DELAY_ENABLED
        self.delay_threshold = Config.FALL_DOWN_DELAY_THRESHOLD
        self.cooldown = Config.FALL_DOWN_COOLDOWN
        self.iou_threshold = Config.FALL_DOWN_IOU_THRESHOLD
        logger.info(f"摔倒延迟告警配置已更新: 延迟阈值={self.delay_threshold}秒, 冷却时间={self.cooldown}秒")


fall_down_service = FallDownService()
