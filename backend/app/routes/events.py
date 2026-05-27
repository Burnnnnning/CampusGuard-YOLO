"""
异常事件相关路由 - 多摄像头模式
"""

# Flask 蓝图、请求解析、JSON 响应与文件发送
from flask import Blueprint, request, jsonify, send_file
import os
from datetime import datetime
import logging

# 业务服务层：事件管理
from app.services.event_service import event_service
from app.models import Camera
# 统一业务响应格式封装
from app.utils.response_util import make_response_data

# 本模块日志记录器
logger = logging.getLogger(__name__)

# backend 项目根目录，用于拼接截图文件的绝对路径
# 获取当前py文件所在后端目录的绝对路径
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 创建事件蓝图，URL 前缀统一以 /api/events 开头
events_bp = Blueprint('events', __name__)

# 历史查询界面的表格数据模块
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
        # 从查询参数中解析所有可选的过滤条件
        camera_id = request.args.get('camera_id', type=int)
        anomaly_type = request.args.get('anomaly_type')
        start_time = request.args.get('start_time')
        end_time = request.args.get('end_time')
        status = request.args.get('status')
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 20, type=int)

        # 调用服务层进行分页查询，返回 {events, total, stats}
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


# 最新告警模块，给出limit=20的条数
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
        # 从查询参数中获取 limit，最多 100 条
        limit = request.args.get('limit', 10, type=int)
        limit = min(limit, 100)

        # 调用服务层获取最近事件
        # 指定参数名传参，避免默认值被覆盖
        events = event_service.get_recent_events(limit=limit)

        return jsonify(make_response_data(data=events))
    except Exception as e:
        logger.error(f"获取最近事件失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500

# 查看详情中被使用的事件ID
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
        # 调用服务层按 ID 查询事件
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
        # 先查事件是否存在
        # 指定参数名传参，避免默认值被覆盖
        event = event_service.get_event(event_id)
        if not event:
            return jsonify(make_response_data(message="事件不存在", code=404)), 404

        # 获取截图路径，未关联截图则返回 404
        screenshot_path = event.get('screenshot_path')
        if not screenshot_path:
            return jsonify(make_response_data(message="截图不存在", code=404)), 404

        # 拼接绝对路径，文件不存在则返回 404
        absolute_path = os.path.join(BACKEND_DIR, screenshot_path)
        if not os.path.exists(absolute_path):
            return jsonify(make_response_data(message="截图文件不存在", code=404)), 404

        # 以 JPEG 图片形式返回，不作为下载附件
        return send_file(
            absolute_path,
            mimetype='image/jpeg',
            as_attachment=False
        )
    except Exception as e:
        logger.error(f"获取事件截图失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500

# 事件的处理状态更新 processed与pending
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
        # 解析 POST 请求体中的 status 字段
        data = request.get_json()
        # 检查请求体是否包含 status 字段
        if not data or 'status' not in data:
            return jsonify(make_response_data(message="缺少status参数", code=400)), 400

        # 仅允许 pending 或 processed 两种状态
        # [‘status’]取得请求体中的状态值
        status = data['status']
        if status not in ['pending', 'processed']:
            return jsonify(make_response_data(message="无效的状态值，只支持pending或processed", code=400)), 400

        # 调用服务层更新状态
        # 指定参数名传参，避免默认值被覆盖
        success = event_service.update_event_status(event_id, status)
        if success:
            return jsonify(make_response_data(message="状态更新成功"))
        else:
            return jsonify(make_response_data(message="事件不存在", code=404)), 404
    except Exception as e:
        logger.error(f"更新事件状态失败: {e}")
        return jsonify(make_response_data(message=f"更新失败: {e}", code=500)), 500

# 历史查询界面中的事件类型下拉框，给出所有事件类型列表
@events_bp.route('/api/events/types', methods=['GET'])
def get_event_types():
    """
    获取所有事件类型

    Returns:
        JSON: 事件类型列表
    """
    try:
        # 调用服务层查询数据库中所有已记录的事件类型
        types = event_service.get_event_types()
        return jsonify(make_response_data(data=types))
    except Exception as e:
        logger.error(f"获取事件类型失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500

# 主界面中的今日警报数量模块
@events_bp.route('/api/alerts/today', methods=['GET'])
def get_today_alerts():
    """
    获取今日警报数量

    Returns:
        JSON: 今日警报列表，result['events']是一个列表，每个元素是一个事件对象，数目由前端计算
    """
    try:
        from datetime import date
        # 以今天零点为起点，查询当天所有事件（最多 1000 条）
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
