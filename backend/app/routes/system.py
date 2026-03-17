"""
系统信息相关路由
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
            'version': '1.0.0',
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
        # CPU 信息
        cpu_percent = psutil.cpu_percent(interval=1)

        # 内存信息
        memory = psutil.virtual_memory()

        # 磁盘信息
        disk = psutil.disk_usage('/')

        # 活跃流数量
        active_streams = len(stream_service.active_streams)

        # 最近事件统计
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
            'streams': {
                'active_count': active_streams,
                'max_streams': Config.MAX_STREAMS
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
                'max_streams': Config.MAX_STREAMS,
                'stream_frame_rate': Config.STREAM_FRAME_RATE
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
        # 检查数据库连接
        from app.models import db
        db.session.execute(db.text('SELECT 1'))

        health = {
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'services': {
                'database': 'connected',
                'model': 'loaded' if detector.model else 'not_loaded',
                'streams': len(stream_service.active_streams)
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

        # 统计各表数据量
        camera_count = Camera.query.count()
        event_count = Event.query.count()

        # 获取数据库大小（简化版本）
        db_status = {
            'cameras': {
                'total': camera_count,
                'active': len(stream_service.active_streams)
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


@system_bp.route('/api/system/logs', methods=['GET'])
def get_system_logs():
    """
    获取系统日志（预留接口）

    Query Parameters:
        level: 日志级别（INFO, WARNING, ERROR）
        limit: 返回条数（默认100）

    Returns:
        JSON: 日志列表
    """
    try:
        # 预留接口，实际日志获取需要结合日志配置
        # 可以从日志文件或数据库日志表中读取

        return jsonify(make_response_data(
            data=[],
            message="日志功能待实现"
        ))
    except Exception as e:
        logger.error(f"获取系统日志失败: {e}")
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
            'version': '1.0.0',
            'build_date': '2025-01-01',
            'description': '校园监控系统 v1.0.0'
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
        # 流统计
        all_streams = stream_service.get_all_cameras()
        active_count = len(stream_service.active_streams)

        # 事件统计
        event_stats = event_service.get_event_statistics(days=30)
        recent_stats = event_service.get_alerts_summary(hours=24)

        statistics = {
            'streams': {
                'total': len(all_streams),
                'active': active_count,
                'inactive': len(all_streams) - active_count
            },
            'events': {
                'total_30_days': event_stats['total_count'],
                'recent_24h': recent_stats['recent_count'],
                'by_type': event_stats['by_type']
            },
            'cameras_by_location': {}
        }

        # 按位置统计摄像头
        for stream in all_streams:
            location = stream.get('location', '未命名')
            statistics['cameras_by_location'][location] = \
                statistics['cameras_by_location'].get(location, 0) + 1

        return jsonify(make_response_data(data=statistics))
    except Exception as e:
        logger.error(f"获取系统统计失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500
