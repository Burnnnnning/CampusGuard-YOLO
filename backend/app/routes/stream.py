"""
视频流相关路由
支持 RTSP 视频流和本地视频文件检测
"""
from flask import Blueprint, request, jsonify, Response, send_file
import cv2
import numpy as np
from datetime import datetime
import logging

from app.services.stream_service import stream_service
from app.services.detector_service import detector
from app.utils.response_util import make_response_data

logger = logging.getLogger(__name__)

stream_bp = Blueprint('stream', __name__)


@stream_bp.route('/api/streams', methods=['GET'])
def get_all_streams():
    """
    获取所有视频流列表

    Returns:
        JSON: 所有视频流的信息
    """
    try:
        streams = stream_service.get_all_cameras()
        return jsonify(make_response_data(data=streams))
    except Exception as e:
        logger.error(f"获取视频流列表失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@stream_bp.route('/api/streams/<int:camera_id>', methods=['GET'])
def get_stream(camera_id: int):
    """
    获取指定摄像头的详细信息

    Args:
        camera_id: 摄像头ID

    Returns:
        JSON: 摄像头信息
    """
    try:
        camera = stream_service.get_camera(camera_id)
        if not camera:
            return jsonify(make_response_data(message="摄像头不存在", code=404)), 404
        return jsonify(make_response_data(data=camera))
    except Exception as e:
        logger.error(f"获取摄像头信息失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@stream_bp.route('/api/streams/<int:camera_id>/start', methods=['POST'])
def start_stream(camera_id: int):
    """
    启动指定摄像头的视频流检测

    Args:
        camera_id: 摄像头ID

    Returns:
        JSON: 启动结果
    """
    try:
        success = stream_service.start_stream(camera_id)
        if success:
            return jsonify(make_response_data(message="视频流已启动"))
        else:
            return jsonify(make_response_data(message="启动失败或流已存在", code=400)), 400
    except Exception as e:
        logger.error(f"启动视频流失败: {e}")
        return jsonify(make_response_data(message=f"启动失败: {e}", code=500)), 500


@stream_bp.route('/api/streams/<int:camera_id>/stop', methods=['POST'])
def stop_stream(camera_id: int):
    """
    停止指定摄像头的视频流检测

    Args:
        camera_id: 摄像头ID

    Returns:
        JSON: 停止结果
    """
    try:
        success = stream_service.stop_stream(camera_id)
        if success:
            return jsonify(make_response_data(message="视频流已停止"))
        else:
            return jsonify(make_response_data(message="停止失败或流不存在", code=400)), 400
    except Exception as e:
        logger.error(f"停止视频流失败: {e}")
        return jsonify(make_response_data(message=f"停止失败: {e}", code=500)), 500


@stream_bp.route('/api/streams/status', methods=['GET'])
def get_all_stream_status():
    """
    获取所有视频流的状态

    Returns:
        JSON: 所有流状态信息
    """
    try:
        all_cameras = stream_service.get_all_cameras()
        status_list = []
        for camera in all_cameras:
            camera_id = camera.get('camera_id')
            status = stream_service.get_stream_status(camera_id)
            status_list.append({
                'camera_id': camera_id,
                'location': camera.get('location'),
                'status': 'running' if status and status.get('is_running') else 'stopped',
                'rtsp_url': camera.get('rtsp_url')
            })
        return jsonify(make_response_data(data=status_list))
    except Exception as e:
        logger.error(f"获取所有流状态失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@stream_bp.route('/api/streams/<int:camera_id>/status', methods=['GET'])
def get_stream_status(camera_id: int):
    """
    获取指定摄像头的流状态

    Args:
        camera_id: 摄像头ID

    Returns:
        JSON: 流状态信息
    """
    try:
        status = stream_service.get_stream_status(camera_id)
        if status:
            return jsonify(make_response_data(data=status))
        else:
            return jsonify(make_response_data(message="流不存在", code=404)), 404
    except Exception as e:
        logger.error(f"获取流状态失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@stream_bp.route('/api/streams/<int:camera_id>/frame', methods=['GET'])
def get_stream_frame(camera_id: int):
    """
    获取指定摄像头的最新帧图像（带检测框）

    Args:
        camera_id: 摄像头ID

    Returns:
        Response: JPEG 图像
    """
    try:
        frame = stream_service.get_latest_frame(camera_id)
        if frame is None:
            return jsonify(make_response_data(message="流不存在或未启动", code=404)), 404

        # 获取检测结果
        detections = stream_service.get_latest_detections(camera_id)

        # 绘制检测框
        annotated_frame = detector.draw_detections(frame, detections)

        # 编码为 JPEG
        ret, buffer = cv2.imencode('.jpg', annotated_frame)
        if not ret:
            return jsonify(make_response_data(message="图像编码失败", code=500)), 500

        return Response(
            buffer.tobytes(),
            mimetype='image/jpeg',
            headers={
                'Cache-Control': 'no-store, no-cache, must-revalidate',
                'Pragma': 'no-cache',
            }
        )
    except Exception as e:
        logger.error(f"获取视频帧失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@stream_bp.route('/api/streams/<int:camera_id>/detections', methods=['GET'])
def get_stream_detections(camera_id: int):
    """
    获取指定摄像头的最新检测结果

    Args:
        camera_id: 摄像头ID

    Returns:
        JSON: 检测结果列表
    """
    try:
        detections = stream_service.get_latest_detections(camera_id)
        return jsonify(make_response_data(data=detections))
    except Exception as e:
        logger.error(f"获取检测结果失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@stream_bp.route('/api/cameras', methods=['POST'])
def add_camera():
    """
    添加新的摄像头

    Request Body:
        camera_id: 摄像头ID
        rtsp_url: RTSP 地址
        location: 位置描述（可选）

    Returns:
        JSON: 添加结果
    """
    try:
        data = request.get_json()
        camera_id = data.get('camera_id')
        rtsp_url = data.get('rtsp_url')
        location = data.get('location', '')

        if not camera_id or not rtsp_url:
            return jsonify(make_response_data(message="缺少必要参数", code=400)), 400

        success = stream_service.add_camera(camera_id, rtsp_url, location)
        if success:
            return jsonify(make_response_data(message="摄像头添加成功"))
        else:
            return jsonify(make_response_data(message="添加失败或摄像头已存在", code=400)), 400
    except Exception as e:
        logger.error(f"添加摄像头失败: {e}")
        return jsonify(make_response_data(message=f"添加失败: {e}", code=500)), 500


@stream_bp.route('/api/cameras/<int:camera_id>', methods=['PUT'])
def update_camera(camera_id: int):
    """
    更新摄像头信息

    Args:
        camera_id: 摄像头ID

    Request Body:
        rtsp_url: RTSP 地址（可选）
        location: 位置描述（可选）

    Returns:
        JSON: 更新结果
    """
    try:
        from app.models import Camera, db

        data = request.get_json()
        rtsp_url = data.get('rtsp_url')
        location = data.get('location')

        camera = Camera.query.filter_by(camera_id=camera_id).first()
        if not camera:
            return jsonify(make_response_data(message="摄像头不存在", code=404)), 404

        if rtsp_url:
            camera.rtsp_url = rtsp_url
        if location is not None:
            camera.location = location

        db.session.commit()

        return jsonify(make_response_data(message="摄像头更新成功"))
    except Exception as e:
        db.session.rollback()
        logger.error(f"更新摄像头失败: {e}")
        return jsonify(make_response_data(message=f"更新失败: {e}", code=500)), 500


@stream_bp.route('/api/cameras/<int:camera_id>', methods=['DELETE'])
def delete_camera(camera_id: int):
    """
    删除指定摄像头

    Args:
        camera_id: 摄像头ID

    Returns:
        JSON: 删除结果
    """
    try:
        success = stream_service.delete_camera(camera_id)
        if success:
            return jsonify(make_response_data(message="摄像头删除成功"))
        else:
            return jsonify(make_response_data(message="删除失败或摄像头不存在", code=404)), 404
    except Exception as e:
        logger.error(f"删除摄像头失败: {e}")
        return jsonify(make_response_data(message=f"删除失败: {e}", code=500)), 500


@stream_bp.route('/api/detect/video', methods=['POST'])
def detect_video_file():
    """
    对本地视频文件进行检测

    Request Body:
        video_path: 视频文件路径

    Returns:
        JSON: 检测结果
    """
    try:
        data = request.get_json()
        video_path = data.get('video_path')

        if not video_path:
            return jsonify(make_response_data(message="缺少视频路径", code=400)), 400

        # 存储检测结果
        all_detections = []

        def detection_callback(frame, detections, frame_count):
            """检测回调函数"""
            for detection in detections:
                all_detections.append({
                    'frame_count': frame_count,
                    'class_name': detection['class_name'],
                    'class_name_cn': detection['class_name_cn'],
                    'confidence': detection['confidence'],
                    'is_anomaly': detection['is_anomaly'],
                    'bbox': detection['bbox']
                })

        # 执行检测
        success = detector.detect_video_file(video_path, detection_callback)

        if success:
            return jsonify(make_response_data(data=all_detections, message="检测完成"))
        else:
            return jsonify(make_response_data(message="检测失败", code=500)), 500

    except Exception as e:
        logger.error(f"视频文件检测失败: {e}")
        return jsonify(make_response_data(message=f"检测失败: {e}", code=500)), 500


@stream_bp.route('/api/detect/threshold', methods=['PUT'])
def set_confidence_threshold():
    """
    设置检测置信度阈值

    Request Body:
        threshold: 置信度阈值 (0-1)

    Returns:
        JSON: 设置结果
    """
    try:
        data = request.get_json()
        threshold = data.get('threshold')

        if threshold is None:
            return jsonify(make_response_data(message="缺少阈值参数", code=400)), 400

        if not 0 <= threshold <= 1:
            return jsonify(make_response_data(message="阈值必须在0-1之间", code=400)), 400

        detector.set_confidence_threshold(threshold)

        return jsonify(make_response_data(message="置信度阈值已设置"))
    except Exception as e:
        logger.error(f"设置置信度阈值失败: {e}")
        return jsonify(make_response_data(message=f"设置失败: {e}", code=500)), 500


@stream_bp.route('/api/detect/classes', methods=['GET'])
def get_detection_classes():
    """
    获取支持的检测类别

    Returns:
        JSON: 检测类别信息
    """
    try:
        from app.config import Config

        return jsonify(make_response_data(data={
            'model_classes': Config.MODEL_CLASSES,
            'anomaly_classes': Config.ANOMALY_CLASSES,
            'normal_classes': Config.NORMAL_CLASSES,
            'confidence_threshold': detector.confidence_threshold
        }))
    except Exception as e:
        logger.error(f"获取检测类别失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@stream_bp.route('/api/streams/<int:camera_id>/feed', methods=['GET'])
def get_stream_feed(camera_id: int):
    """
    获取MJPEG视频流（用于前端img标签显示）

    Args:
        camera_id: 摄像头ID

    Returns:
        Response: MJPEG流
    """
    def generate_frames():
        while True:
            try:
                frame = stream_service.get_latest_frame(camera_id)
                if frame is not None:
                    detections = stream_service.get_latest_detections(camera_id)
                    annotated_frame = detector.draw_detections(frame, detections)
                    ret, buffer = cv2.imencode('.jpg', annotated_frame)
                    if ret:
                        yield (b'--frame\r\n'
                               b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
                import time
                time.sleep(0.033)
            except Exception as e:
                logger.error(f"生成视频帧失败: {e}")
                break

    try:
        status = stream_service.get_stream_status(camera_id)
        if not status or not status.get('is_running'):
            return jsonify(make_response_data(message="流未启动", code=404)), 404

        return Response(
            generate_frames(),
            mimetype='multipart/x-mixed-replace; boundary=frame',
            headers={
                'Cache-Control': 'no-store, no-cache, must-revalidate',
                'Pragma': 'no-cache',
                'Access-Control-Allow-Origin': '*'
            }
        )
    except Exception as e:
        logger.error(f"获取视频流失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@stream_bp.route('/api/streams/videos/list', methods=['GET'])
def list_video_files():
    """
    列出可用的视频文件

    Query Parameters:
        directory: 指定目录路径（可选）

    Returns:
        JSON: 视频文件列表
    """
    import os
    try:
        directory = request.args.get('directory')
        if directory is None:
            directory = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'videos')

        if not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)
            return jsonify(make_response_data(data=[]))

        video_extensions = {'.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv'}
        video_files = []

        for filename in os.listdir(directory):
            ext = os.path.splitext(filename)[1].lower()
            if ext in video_extensions:
                filepath = os.path.join(directory, filename)
                video_files.append({
                    'name': filename,
                    'path': filepath,
                    'size': os.path.getsize(filepath),
                    'modified_time': datetime.fromtimestamp(os.path.getmtime(filepath)).isoformat()
                })

        return jsonify(make_response_data(data=video_files))
    except Exception as e:
        logger.error(f"列出视频文件失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@stream_bp.route('/api/streams/videos/<int:camera_id>/anomalies', methods=['GET'])
def get_video_anomalies(camera_id: int):
    """
    获取指定视频的异常检测结果

    Args:
        camera_id: 摄像头ID

    Returns:
        JSON: 异常事件列表
    """
    try:
        from app.services.event_service import event_service

        events = event_service.search_events(
            camera_id=camera_id,
            page=1,
            page_size=100
        )

        return jsonify(make_response_data(data=events))
    except Exception as e:
        logger.error(f"获取视频异常失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500
