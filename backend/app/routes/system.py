"""
系统信息相关路由 - 单摄像头模式
"""
from flask import Blueprint, jsonify
import logging
import psutil
import os
from datetime import datetime

from app.services.stream_service import stream_service
from app.services.event_service import event_service
from app.services.detector_service import detector
from app.config import Config
from app.utils.response_util import make_response_data

logger = logging.getLogger(__name__)

system_bp = Blueprint('system', __name__)


@system_bp.route('/api/system/info', methods=['GET'])
def get_system_info():
    """
    获取系统基本信息

    Returns:
        JSON: 系统信息
    """
    try:
        info = {
            'app_name': '校园监控系统',
            'version': '3.0.0',
            'mode': '单摄像头模式',
            'description': '基于 YOLO 的校园异常行为检测系统',
            'python_version': f"{psutil.sys.version_info.major}.{psutil.sys.version_info.minor}.{psutil.sys.version_info.micro}",
            'current_time': datetime.now().isoformat()
        }
        return jsonify(make_response_data(data=info))
    except Exception as e:
        logger.error(f"获取系统信息失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@system_bp.route('/api/system/status', methods=['GET'])
def get_system_status():
    """
    获取系统运行状态

    Returns:
        JSON: 系统状态信息
    """
    try:
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')

        stream_status = stream_service.get_stream_status()
        if isinstance(stream_status, list):
            is_streaming = len(stream_status) > 0
            location = stream_status[0].get('location', '') if stream_status else ''
        else:
            is_streaming = stream_status.get('is_running', False) if stream_status else False
            location = stream_status.get('location', '') if stream_status else ''

        recent_stats = event_service.get_alerts_summary(hours=1)

        status = {
            'cpu': {
                'usage_percent': cpu_percent,
                'core_count': psutil.cpu_count()
            },
            'memory': {
                'total': memory.total,
                'available': memory.available,
                'used': memory.used,
                'usage_percent': memory.percent
            },
            'disk': {
                'total': disk.total,
                'used': disk.used,
                'free': disk.free,
                'usage_percent': disk.percent
            },
            'stream': {
                'is_running': is_streaming,
                'location': location
            },
            'events': {
                'recent_hour_count': recent_stats.get('recent_count', 0)
            },
            'model': {
                'loaded': detector.model is not None,
                'confidence_threshold': detector.confidence_threshold,
                'anomaly_classes': list(Config.ANOMALY_CLASSES.values())
            }
        }
        return jsonify(make_response_data(data=status))
    except Exception as e:
        logger.error(f"获取系统状态失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@system_bp.route('/api/system/config', methods=['GET'])
def get_system_config():
    """
    获取系统配置信息（脱敏）

    Returns:
        JSON: 系统配置
    """
    try:
        config = {
            'model': {
                'model_path': Config.MODEL_PATH,
                'confidence_threshold': Config.CONFIDENCE_THRESHOLD,
                'anomaly_classes': Config.ANOMALY_CLASSES,
                'normal_classes': Config.NORMAL_CLASSES
            },
            'stream': {
                'rtsp_timeout': Config.RTSP_TIMEOUT,
                'stream_frame_rate': Config.STREAM_FRAME_RATE,
                'default_source': Config.DEFAULT_VIDEO_SOURCE,
                'default_location': Config.DEFAULT_CAMERA_LOCATION
            },
            'cors_origins': Config.CORS_ORIGINS,
            'debug_mode': Config.DEBUG
        }
        return jsonify(make_response_data(data=config))
    except Exception as e:
        logger.error(f"获取系统配置失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@system_bp.route('/api/system/health', methods=['GET'])
def health_check():
    """
    健康检查接口

    Returns:
        JSON: 健康状态
    """
    try:
        from app.models import db
        db.session.execute(db.text('SELECT 1'))

        stream_status = stream_service.get_stream_status()
        if isinstance(stream_status, list):
            is_streaming = len(stream_status) > 0
        else:
            is_streaming = stream_status.get('is_running', False) if stream_status else False

        health = {
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'services': {
                'database': 'connected',
                'model': 'loaded' if detector.model else 'not_loaded',
                'stream': 'running' if is_streaming else 'stopped'
            }
        }
        return jsonify(health), 200
    except Exception as e:
        logger.error(f"健康检查失败: {e}")
        health = {
            'status': 'unhealthy',
            'timestamp': datetime.now().isoformat(),
            'error': str(e)
        }
        return jsonify(health), 503


@system_bp.route('/api/system/databases/status', methods=['GET'])
def get_database_status():
    """
    获取数据库状态信息

    Returns:
        JSON: 数据库状态
    """
    try:
        from app.models import Camera, Event, db

        camera_count = Camera.query.count()
        event_count = Event.query.count()

        stream_status = stream_service.get_stream_status()
        if isinstance(stream_status, list):
            is_streaming = len(stream_status) > 0
        else:
            is_streaming = stream_status.get('is_running', False) if stream_status else False

        db_status = {
            'camera': {
                'count': camera_count,
                'is_streaming': is_streaming
            },
            'events': {
                'total': event_count
            },
            'connection': 'connected'
        }
        return jsonify(make_response_data(data=db_status))
    except Exception as e:
        logger.error(f"获取数据库状态失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@system_bp.route('/api/system/version', methods=['GET'])
def get_version():
    """
    获取系统版本信息

    Returns:
        JSON: 版本信息
    """
    try:
        version = {
            'version': '3.0.0',
            'mode': '单摄像头模式',
            'build_date': '2025-03-20',
            'description': '校园监控系统 v3.0.0 - 单摄像头模式'
        }
        return jsonify(make_response_data(data=version))
    except Exception as e:
        logger.error(f"获取版本信息失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@system_bp.route('/api/system/statistics', methods=['GET'])
def get_system_statistics():
    """
    获取系统综合统计信息

    Returns:
        JSON: 综合统计数据
    """
    try:
        stream_status = stream_service.get_stream_status()
        if isinstance(stream_status, list):
            is_streaming = len(stream_status) > 0
            location = stream_status[0].get('location', '') if stream_status else ''
        else:
            is_streaming = stream_status.get('is_running', False) if stream_status else False
            location = stream_status.get('location', '') if stream_status else ''

        event_stats = event_service.get_event_statistics(days=30)
        recent_stats = event_service.get_alerts_summary(hours=24)

        statistics = {
            'stream': {
                'is_running': is_streaming,
                'location': location
            },
            'events': {
                'total_30_days': event_stats['total_count'],
                'recent_24h': recent_stats['recent_count'],
                'by_type': event_stats['by_type']
            }
        }

        return jsonify(make_response_data(data=statistics))
    except Exception as e:
        logger.error(f"获取系统统计失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500
