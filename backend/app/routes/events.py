"""
异常事件相关路由
"""
from flask import Blueprint, request, jsonify

from app.services.event_service import EventService
from app.utils import make_response_data, make_response_error

events_bp = Blueprint('events', __name__)

event_service = EventService()


@events_bp.route('', methods=['GET'])
def get_events():
    """
    查询异常事件

    Query Params:
        camera_id: 摄像头ID（可选）
        anomaly_type: 异常类型（可选）
        start_time: 开始时间（可选）
        end_time: 结束时间（可选）
        handled: 是否已处理（可选）
        limit: 返回数量限制（默认100）
        offset: 偏移量（默认0）
    """
    try:
        camera_id = request.args.get('camera_id', type=int)
        anomaly_type = request.args.get('anomaly_type')
        start_time = request.args.get('start_time')
        end_time = request.args.get('end_time')
        handled = request.args.get('handled', type=bool)
        limit = request.args.get('limit', 100, type=int)
        offset = request.args.get('offset', 0, type=int)

        events = event_service.query_events(
            camera_id=camera_id,
            anomaly_type=anomaly_type,
            start_time=start_time,
            end_time=end_time,
            handled=handled,
            limit=limit,
            offset=offset
        )

        return jsonify(make_response_data(data=events))

    except Exception as e:
        return jsonify(make_response_error(500, '查询事件失败', str(e)))


@events_bp.route('/<int:event_id>', methods=['GET'])
def get_event(event_id: int):
    """
    获取单个事件详情

    URL Param:
        event_id: 事件ID
    """
    try:
        event = event_service.get_event(event_id)

        if event:
            return jsonify(make_response_data(data=event))
        else:
            return jsonify(make_response_error(404, '事件不存在'))

    except Exception as e:
        return jsonify(make_response_error(500, '获取事件失败', str(e)))


@events_bp.route('/<int:event_id>/handle', methods=['POST'])
def handle_event(event_id: int):
    """
    标记事件为已处理

    URL Param:
        event_id: 事件ID

    Request Body:
        {
            "handled": true
        }
    """
    try:
        data = request.get_json() or {}
        handled = data.get('handled', True)

        success = event_service.mark_handled(event_id, handled)

        if success:
            return jsonify(make_response_data(message='事件状态更新成功'))
        else:
            return jsonify(make_response_error(404, '事件不存在'))

    except Exception as e:
        return jsonify(make_response_error(500, '更新事件状态失败', str(e)))


@events_bp.route('/<int:event_id>', methods=['DELETE'])
def delete_event(event_id: int):
    """
    删除事件

    URL Param:
        event_id: 事件ID
    """
    try:
        success = event_service.delete_event(event_id)

        if success:
            return jsonify(make_response_data(message='事件删除成功'))
        else:
            return jsonify(make_response_error(404, '事件不存在'))

    except Exception as e:
        return jsonify(make_response_error(500, '删除事件失败', str(e)))


@events_bp.route('/statistics', methods=['GET'])
def get_statistics():
    """
    获取事件统计信息

    Query Params:
        camera_id: 摄像头ID（可选）
    """
    try:
        camera_id = request.args.get('camera_id', type=int)
        stats = event_service.get_statistics(camera_id)

        return jsonify(make_response_data(data=stats))

    except Exception as e:
        return jsonify(make_response_error(500, '获取统计信息失败', str(e)))
