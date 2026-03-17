"""
异常事件相关路由
"""
from flask import Blueprint, request, jsonify, send_file
import os
from datetime import datetime, timedelta
import logging

from app.services.event_service import event_service
from app.services.stream_service import stream_service
from app.models import Camera
from app.utils.response_util import make_response_data

logger = logging.getLogger(__name__)

events_bp = Blueprint('events', __name__)


@events_bp.route('/api/events', methods=['GET'])
def get_events():
    """
    多维度查询异常事件
    支持按时间、地点、事件类型等条件查询

    Query Parameters:
        camera_id: 摄像头ID（可选）
        anomaly_type: 异常类型（可选）
        start_time: 开始时间（可选，ISO格式）
        end_time: 结束时间（可选，ISO格式）
        page: 页码（默认1）
        page_size: 每页数量（默认20）

    Returns:
        JSON: 分页事件列表
    """
    try:
        camera_id = request.args.get('camera_id', type=int)
        anomaly_type = request.args.get('anomaly_type')
        start_time = request.args.get('start_time')
        end_time = request.args.get('end_time')
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 20, type=int)

        result = event_service.search_events(
            camera_id=camera_id,
            anomaly_type=anomaly_type,
            start_time=start_time,
            end_time=end_time,
            page=page,
            page_size=page_size
        )

        return jsonify(make_response_data(data=result))
    except Exception as e:
        logger.error(f"查询事件列表失败: {e}")
        return jsonify(make_response_data(message=f"查询失败: {e}", code=500)), 500


@events_bp.route('/api/events/recent', methods=['GET'])
def get_recent_events():
    """
    获取最近的异常事件

    Query Parameters:
        limit: 返回数量限制（默认10）

    Returns:
        JSON: 最近的事件列表
    """
    try:
        limit = request.args.get('limit', 10, type=int)
        limit = min(limit, 100)  # 最大返回100条

        events = event_service.get_recent_events(limit=limit)

        return jsonify(make_response_data(data=events))
    except Exception as e:
        logger.error(f"获取最近事件失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@events_bp.route('/api/events/<int:event_id>', methods=['GET'])
def get_event(event_id: int):
    """
    获取指定事件的详细信息

    Args:
        event_id: 事件ID

    Returns:
        JSON: 事件详细信息
    """
    try:
        event = event_service.get_event(event_id)
        if not event:
            return jsonify(make_response_data(message="事件不存在", code=404)), 404

        return jsonify(make_response_data(data=event))
    except Exception as e:
        logger.error(f"获取事件详情失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@events_bp.route('/api/events/<int:event_id>/screenshot', methods=['GET'])
def get_event_screenshot(event_id: int):
    """
    获取指定事件关联的截图

    Args:
        event_id: 事件ID

    Returns:
        Response: 图像文件
    """
    try:
        event = event_service.get_event(event_id)
        if not event:
            return jsonify(make_response_data(message="事件不存在", code=404)), 404

        screenshot_path = event.get('screenshot_path')
        if not screenshot_path or not os.path.exists(screenshot_path):
            return jsonify(make_response_data(message="截图不存在", code=404)), 404

        return send_file(
            screenshot_path,
            mimetype='image/jpeg',
            as_attachment=False
        )
    except Exception as e:
        logger.error(f"获取事件截图失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@events_bp.route('/api/events/<int:event_id>', methods=['DELETE'])
def delete_event(event_id: int):
    """
    删除指定事件

    Args:
        event_id: 事件ID

    Returns:
        JSON: 删除结果
    """
    try:
        success = event_service.delete_event(event_id)
        if success:
            return jsonify(make_response_data(message="事件删除成功"))
        else:
            return jsonify(make_response_data(message="事件不存在", code=404)), 404
    except Exception as e:
        logger.error(f"删除事件失败: {e}")
        return jsonify(make_response_data(message=f"删除失败: {e}", code=500)), 500


@events_bp.route('/api/events/statistics', methods=['GET'])
def get_event_statistics():
    """
    获取事件统计信息

    Query Parameters:
        days: 统计天数（默认7）

    Returns:
        JSON: 统计数据
    """
    try:
        days = request.args.get('days', 7, type=int)
        days = min(days, 365)  # 最多统计365天

        stats = event_service.get_event_statistics(days=days)

        return jsonify(make_response_data(data=stats))
    except Exception as e:
        logger.error(f"获取事件统计失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@events_bp.route('/api/events/types', methods=['GET'])
def get_event_types():
    """
    获取所有事件类型

    Returns:
        JSON: 事件类型列表
    """
    try:
        types = event_service.get_event_types()
        return jsonify(make_response_data(data=types))
    except Exception as e:
        logger.error(f"获取事件类型失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@events_bp.route('/api/events/locations', methods=['GET'])
def get_event_locations():
    """
    获取所有事件发生的位置

    Returns:
        JSON: 位置列表
    """
    try:
        cameras = Camera.query.all()
        locations = list(set([c.location for c in cameras if c.location]))
        return jsonify(make_response_data(data=locations))
    except Exception as e:
        logger.error(f"获取事件位置失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@events_bp.route('/api/alerts/summary', methods=['GET'])
def get_alerts_summary():
    """
    获取警报摘要

    Query Parameters:
        hours: 统计小时数（默认24）

    Returns:
        JSON: 警报摘要
    """
    try:
        hours = request.args.get('hours', 24, type=int)
        hours = min(hours, 720)  # 最多统计30天

        summary = event_service.get_alerts_summary(hours=hours)

        return jsonify(make_response_data(data=summary))
    except Exception as e:
        logger.error(f"获取警报摘要失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@events_bp.route('/api/alerts/subscribe', methods=['POST'])
def subscribe_alerts():
    """
    注册警报订阅（预留接口）

    实际实现需要使用 WebSocket 或 Server-Sent Events

    Request Body:
        endpoint: 回调端点
        filter: 过滤条件（可选）

    Returns:
        JSON: 注册结果
    """
    try:
        data = request.get_json()
        endpoint = data.get('endpoint')

        if not endpoint:
            return jsonify(make_response_data(message="缺少回调端点", code=400)), 400

        # 这里预留接口，实际实现需要结合 WebSocket 或 SSE
        # event_service.register_alert_callback(callback_function)

        return jsonify(make_response_data(message="订阅成功（WebSocket/SSE 待实现）"))
    except Exception as e:
        logger.error(f"订阅警报失败: {e}")
        return jsonify(make_response_data(message=f"订阅失败: {e}", code=500)), 500


@events_bp.route('/api/events/export', methods=['POST'])
def export_events():
    """
    导出事件数据（预留接口）

    Request Body:
        start_time: 开始时间
        end_time: 结束时间
        format: 导出格式（json, csv）
        camera_id: 摄像头ID（可选）
        anomaly_type: 异常类型（可选）

    Returns:
        Response: 导出文件
    """
    try:
        data = request.get_json()
        start_time = data.get('start_time')
        end_time = data.get('end_time')
        export_format = data.get('format', 'json')
        camera_id = data.get('camera_id')
        anomaly_type = data.get('anomaly_type')

        if not start_time or not end_time:
            return jsonify(make_response_data(message="缺少时间参数", code=400)), 400

        # 查询事件数据
        result = event_service.search_events(
            camera_id=camera_id,
            anomaly_type=anomaly_type,
            start_time=start_time,
            end_time=end_time,
            page=1,
            page_size=10000
        )

        # 预留接口，实际导出逻辑需要根据格式实现
        return jsonify(make_response_data(data=result, message="导出数据已获取"))
    except Exception as e:
        logger.error(f"导出事件失败: {e}")
        return jsonify(make_response_data(message=f"导出失败: {e}", code=500)), 500
