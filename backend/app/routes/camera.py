"""
摄像头管理路由模块

提供摄像头 CRUD 操作的 RESTful API 接口，支持多摄像头模式。
采用软删除策略：删除摄像头时仅将 status 标记为 'deleted'，
保留数据库记录及其关联的异常事件，避免历史数据丢失。

路由列表:
    GET    /api/cameras          - 获取摄像头列表（支持 include_deleted 参数）
    POST   /api/cameras          - 创建新摄像头
    PUT    /api/cameras/<id>     - 更新摄像头配置
    DELETE /api/cameras/<id>     - 软删除摄像头

摄像头状态说明:
    running   - 视频流正在运行
    stopped   - 已停止，可重新启动
    deleted   - 已软删除，保留记录但不可操作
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

    默认返回未删除的摄像头（status != 'deleted'），用于监控页面。
    传入 include_deleted=true 时返回全量数据（含已删除），
    供历史查询页面筛选已删除摄像头的关联事件。

    Query Parameters:
        include_deleted (str): 是否包含已删除摄像头，'true' 表示包含，默认 'false'

    Returns:
        JSON: 包含摄像头对象数组的响应
            data (list): 摄像头列表，每项包含 id, name, url, location, status, source_type

    HTTP Status:
        200 - 查询成功
        500 - 服务器内部错误
    """
    try:
        # URL 查询参数均为字符串，通过 .lower() 统一大小写后
        # 与 'true' 字面量比较，安全地将字符串转为布尔值
        # .get()获取到的是字符串 'true' ，不是布尔值 True
        include_deleted = request.args.get('include_deleted', 'false').lower() == 'true'
        if include_deleted:
            cameras = Camera.get_all_cameras_include_deleted()
        else:
            cameras = Camera.get_all_cameras()
        camera_list = [camera.to_dict() for camera in cameras]
        return jsonify(make_response_data(data=camera_list))
    except Exception as e:
        logger.error(f"获取摄像头列表失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@camera_bp.route('/api/cameras', methods=['POST'])
def create_camera():
    """
    创建新摄像头

    新建的摄像头初始状态为 'stopped'，需在监控页面手动启动视频流。
    视频源类型支持本地文件和 RTSP 网络串流两种模式。

    Request Body (JSON):
        name (str):         摄像头名称，不可为空，如 "操场入口"
        url (str):          视频源地址，不可为空
                            - 本地文件: "videos/video01.mp4"
                            - RTSP 流:  "rtsp://192.168.1.100:554/stream"
        location (str):     摄像头安装位置描述，可为空字符串，如 "教学楼一楼大厅"
        source_type (str):  视频源类型，'file'（本地文件）或 'rtsp'（网络串流），默认 'file'

    Returns:
        JSON: 创建结果
            data (dict): 新建摄像头的信息对象

    HTTP Status:
        200 - 创建成功
        400 - 参数校验失败（name 或 url 为空）
        500 - 服务器内部错误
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

    支持部分更新：仅传入需要修改的字段，未传入的字段保持不变。
    传入的字段值为空字符串也会被更新为空。

    Args:
        camera_id (int): URL 路径中的摄像头 ID

    Request Body (JSON):
        name (str):        摄像头名称（可选）
        url (str):         视频源地址（可选）
        location (str):    位置描述（可选）
        source_type (str): 视频源类型，'file' 或 'rtsp'（可选）

    Returns:
        JSON: 更新后的摄像头完整信息
            data (dict): 更新后的摄像头对象

    HTTP Status:
        200 - 更新成功
        404 - 摄像头不存在
        500 - 服务器内部错误
    """
    try:
        camera = Camera.get_camera_by_id(camera_id)
        if not camera:
            return jsonify(make_response_data(message="摄像头不存在", code=404)), 404

        data = request.get_json()

        # 仅更新请求体中实际传入的字段，实现部分更新（PATCH-like 语义）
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
    软删除摄像头

    采用软删除策略而非物理删除：
    1. 将摄像头 status 标记为 'deleted'，不在监控页面显示
    2. 保留数据库记录，确保关联的异常事件历史可追溯
    3. 历史查询页面通过 include_deleted=true 仍可筛选该摄像头的记录

    删除前如果摄像头正在运行，会先自动停止视频流，
    避免产生悬空的流处理线程。

    Args:
        camera_id (int): URL 路径中的摄像头 ID

    Returns:
        JSON: 操作结果消息

    HTTP Status:
        200 - 删除成功
        404 - 摄像头不存在
        500 - 服务器内部错误
    """
    try:
        camera = Camera.get_camera_by_id(camera_id)
        if not camera:
            return jsonify(make_response_data(message="摄像头不存在", code=404)), 404

        # 如果正在运行，先停止视频流，避免产生悬空线程
        if camera.status == 'running':
            from app.services.stream_service import stream_service
            stream_service.stop_stream(camera_id)

        # 软删除：只修改状态字段，保留数据库行和关联事件
        camera.status = 'deleted'
        db.session.commit()
        logger.info(f"摄像头 {camera_id} 已软删除（状态标记为deleted）")
        return jsonify(make_response_data(message="摄像头已删除"))
    except Exception as e:
        db.session.rollback()
        logger.error(f"删除摄像头失败: {e}")
        return jsonify(make_response_data(message=f"删除失败: {e}", code=500)), 500
