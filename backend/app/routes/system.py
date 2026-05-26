# -*- coding: utf-8 -*-
"""
系统健康检查路由模块

提供运维监控接口，用于检测系统核心依赖是否正常。
"""

# Flask 蓝图与 JSON 响应
from flask import Blueprint, jsonify
import logging
from datetime import datetime

# 业务服务层：视频流管理与 YOLO 检测器
from app.services.stream_service import stream_service
from app.services.detector_service import detector

# 本模块日志记录器
logger = logging.getLogger(__name__)

# 创建系统管理蓝图，URL 前缀统一以 /api/system 开头
system_bp = Blueprint('system', __name__)


@system_bp.route('/api/system/health', methods=['GET'])
def health_check():
    """
    健康检查接口

    检查系统核心依赖是否正常：
    1. YOLO 模型加载状态
    2. 视频流运行状态

    用于监控系统（Docker healthcheck、Kubernetes liveness probe 等）定期探测。

    Returns:
        200: {"status": "healthy", ...}  所有服务正常
        503: {"status": "unhealthy", ...} 任一服务异常
    """
    try:
        # 获取当前视频流运行状态
        stream_status = stream_service.get_stream_status()
        # 兼容返回值为列表（多路流）或字典（单路流）两种情况
        if isinstance(stream_status, list):
            # 多路流状态，检查是否有任何流在运行
            is_streaming = len(stream_status) > 0
        else:
            # 单路流状态，直接检查 is_running 字段是否存在为 True
            is_streaming = stream_status.get('is_running', False) if stream_status else False

        # 组装健康检查响应体
        health = {
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'services': {
                'model': 'loaded' if detector.model else 'not_loaded',
                'stream': 'running' if is_streaming else 'stopped'
            }
        }
        return jsonify(health), 200
    except Exception as e:
        # 任意依赖异常均标记为 unhealthy，返回 503
        logger.error(f"健康检查失败: {e}")
        health = {
            'status': 'unhealthy',
            'timestamp': datetime.now().isoformat(),
            'error': str(e)
        }
        return jsonify(health), 503
