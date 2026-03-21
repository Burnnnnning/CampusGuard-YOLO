"""
异常事件相关路由 - 多摄像头模式
"""
from flask import Blueprint, request, jsonify, send_file
import os
from datetime import datetime
import logging

from app.services.event_service import event_service
from app.models import Camera
from app.utils.response_util import make_response_data

logger = logging.getLogger(__name__)

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

events_bp = Blueprint('events', __name__)


@events_bp.route('/api/events', methods=['GET'])
def get_events():
    """
    查询异常事件

    Query Parameters:
        camera_id: 摄像头ID（可选）
        anomaly_type: 异常类型（可选）
        start_time: 开始时间（可选，ISO格式）
        end_time: 结束时间（可选，ISO格式）
        status: 事件状态（可选，pending/processed）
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
        status = request.args.get('status')
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 20, type=int)

        result = event_service.search_events(
            camera_id=camera_id,
            anomaly_type=anomaly_type,
            start_time=start_time,
            end_time=end_time,
            status=status,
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
        limit = min(limit, 100)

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
        if not screenshot_path:
            return jsonify(make_response_data(message="截图不存在", code=404)), 404

        absolute_path = os.path.join(BACKEND_DIR, screenshot_path)
        if not os.path.exists(absolute_path):
            return jsonify(make_response_data(message="截图文件不存在", code=404)), 404

        return send_file(
            absolute_path,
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


@events_bp.route('/api/events/<int:event_id>/status', methods=['PUT'])
def update_event_status(event_id: int):
    """
    更新事件状态

    Args:
        event_id: 事件ID

    Request Body:
        status: 新状态（pending/processed）

    Returns:
        JSON: 更新结果
    """
    try:
        data = request.get_json()
        if not data or 'status' not in data:
            return jsonify(make_response_data(message="缺少status参数", code=400)), 400

        status = data['status']
        if status not in ['pending', 'processed']:
            return jsonify(make_response_data(message="无效的状态值，只支持pending或processed", code=400)), 400

        success = event_service.update_event_status(event_id, status)
        if success:
            return jsonify(make_response_data(message="状态更新成功"))
        else:
            return jsonify(make_response_data(message="事件不存在", code=404)), 404
    except Exception as e:
        logger.error(f"更新事件状态失败: {e}")
        return jsonify(make_response_data(message=f"更新失败: {e}", code=500)), 500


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
        days = min(days, 365)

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


@events_bp.route('/api/alerts/today', methods=['GET'])
def get_today_alerts():
    """
    获取今日警报数量

    Returns:
        JSON: 今日警报列表
    """
    try:
        from datetime import date
        start_time = date.today().isoformat()
        result = event_service.search_events(
            start_time=start_time,
            page=1,
            page_size=1000
        )
        return jsonify(make_response_data(data=result['events']))
    except Exception as e:
        logger.error(f"获取今日警报失败: {e}")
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
        hours = min(hours, 720)

        summary = event_service.get_alerts_summary(hours=hours)

        return jsonify(make_response_data(data=summary))
    except Exception as e:
        logger.error(f"获取警报摘要失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500
