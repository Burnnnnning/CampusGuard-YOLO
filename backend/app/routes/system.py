"""
系统信息相关路由
"""
from flask import Blueprint, jsonify

from app.services.stream_service import StreamService
from app.services.event_service import EventService
from app.config import Config
from app.utils import make_response_data, make_response_error

system_bp = Blueprint('system', __name__)

stream_service = StreamService()
event_service = EventService()


@system_bp.route('/info', methods=['GET'])
def get_info():
    """
    获取系统信息

    Returns:
        {
            "code": 200,
            "data": {
                "name": "YOLO校园监控异常行为检测系统",
                "anomaly_types": {"fall": "摔倒", "crowd": "人群聚集"},
                "active_streams": 2,
                "total_events": 150,
                "max_streams": 5
            }
        }
    """
    try:
        stats = event_service.get_statistics()

        return jsonify(make_response_data(data={
            'name': 'YOLO校园监控异常行为检测系统',
            'anomaly_types': Config.ANOMALY_CLASSES,
            'active_streams': len(stream_service.get_all_stats()),
            'total_events': stats.get('total', 0),
            'max_streams': Config.MAX_STREAMS,
            'confidence_threshold': Config.CONFIDENCE_THRESHOLD
        }))

    except Exception as e:
        return jsonify(make_response_error(500, '获取系统信息失败', str(e)))


@system_bp.route('/health', methods=['GET'])
def health_check():
    """
    健康检查

    Returns:
        {
            "code": 200,
            "data": {
                "status": "ok",
                "database": "connected"
            }
        }
    """
    try:
        return jsonify(make_response_data(data={
            'status': 'ok',
            'database': 'connected'
        }))

    except Exception as e:
        return jsonify(make_response_error(500, '健康检查失败', str(e)))


@system_bp.route('/config', methods=['GET'])
def get_config():
    """
    获取系统配置（公开配置）

    Returns:
        {
            "code": 200,
            "data": {
                "anomaly_types": {...},
                "max_streams": 5,
                "confidence_threshold": 0.5
            }
        }
    """
    try:
        return jsonify(make_response_data(data={
            'anomaly_types': Config.ANOMALY_CLASSES,
            'max_streams': Config.MAX_STREAMS,
            'confidence_threshold': Config.CONFIDENCE_THRESHOLD
        }))

    except Exception as e:
        return jsonify(make_response_error(500, '获取配置失败', str(e)))
