"""
摄像头管理路由 - 多摄像头模式
"""
from flask import Blueprint, request, jsonify
import logging

from app.models import Camera, db
from app.utils.response_util import make_response_data

logger = logging.getLogger(__name__)

camera_bp = Blueprint('camera', __name__)


@camera_bp.route('/api/cameras', methods=['GET'])
def get_cameras():
    """
    获取所有摄像头列表

    Returns:
        JSON: 摄像头列表
    """
    try:
        cameras = Camera.get_all_cameras()
        camera_list = [camera.to_dict() for camera in cameras]
        return jsonify(make_response_data(data=camera_list))
    except Exception as e:
        logger.error(f"获取摄像头列表失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@camera_bp.route('/api/cameras/<int:camera_id>', methods=['GET'])
def get_camera(camera_id):
    """
    获取指定摄像头信息

    Args:
        camera_id: 摄像头ID

    Returns:
        JSON: 摄像头信息
    """
    try:
        camera = Camera.get_camera_by_id(camera_id)
        if not camera:
            return jsonify(make_response_data(message="摄像头不存在", code=404)), 404
        return jsonify(make_response_data(data=camera.to_dict()))
    except Exception as e:
        logger.error(f"获取摄像头信息失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@camera_bp.route('/api/cameras', methods=['POST'])
def create_camera():
    """
    创建新摄像头

    Request Body:
        name: 摄像头名称
        url: 视频源地址
        location: 位置描述（可选）
        source_type: 视频源类型 'rtsp' 或 'file'（可选，默认file）

    Returns:
        JSON: 创建结果
    """
    try:
        data = request.get_json()
        name = data.get('name')
        url = data.get('url')
        location = data.get('location', '')
        source_type = data.get('source_type', 'file')

        if not name:
            return jsonify(make_response_data(message="摄像头名称不能为空", code=400)), 400
        if not url:
            return jsonify(make_response_data(message="视频源地址不能为空", code=400)), 400

        camera = Camera.create_camera(name, url, location, source_type)
        return jsonify(make_response_data(data=camera.to_dict(), message="摄像头创建成功"))
    except Exception as e:
        logger.error(f"创建摄像头失败: {e}")
        return jsonify(make_response_data(message=f"创建失败: {e}", code=500)), 500


@camera_bp.route('/api/cameras/<int:camera_id>', methods=['PUT'])
def update_camera(camera_id):
    """
    更新摄像头配置

    Args:
        camera_id: 摄像头ID

    Request Body:
        name: 摄像头名称（可选）
        url: 视频源地址（可选）
        location: 位置描述（可选）
        source_type: 视频源类型（可选）

    Returns:
        JSON: 更新结果
    """
    try:
        camera = Camera.get_camera_by_id(camera_id)
        if not camera:
            return jsonify(make_response_data(message="摄像头不存在", code=404)), 404

        data = request.get_json()
        
        if 'name' in data:
            camera.name = data['name']
        if 'url' in data:
            camera.url = data['url']
        if 'location' in data:
            camera.location = data['location']
        if 'source_type' in data:
            camera.source_type = data['source_type']

        db.session.commit()
        return jsonify(make_response_data(data=camera.to_dict(), message="摄像头配置更新成功"))
    except Exception as e:
        db.session.rollback()
        logger.error(f"更新摄像头配置失败: {e}")
        return jsonify(make_response_data(message=f"更新失败: {e}", code=500)), 500


@camera_bp.route('/api/cameras/<int:camera_id>', methods=['DELETE'])
def delete_camera(camera_id):
    """
    软删除摄像头（将状态标记为deleted，保留关联事件和数据库记录）

    Args:
        camera_id: 摄像头ID

    Returns:
        JSON: 删除结果
    """
    try:
        camera = Camera.get_camera_by_id(camera_id)
        if not camera:
            return jsonify(make_response_data(message="摄像头不存在", code=404)), 404

        # 如果正在运行，先停止视频流
        if camera.status == 'running':
            from app.services.stream_service import stream_service
            stream_service.stop_stream(camera_id)

        # 软删除：只修改状态，不删除数据和关联事件
        camera.status = 'deleted'
        db.session.commit()
        logger.info(f"摄像头 {camera_id} 已软删除（状态标记为deleted）")
        return jsonify(make_response_data(message="摄像头已删除"))
    except Exception as e:
        db.session.rollback()
        logger.error(f"删除摄像头失败: {e}")
        return jsonify(make_response_data(message=f"删除失败: {e}", code=500)), 500
