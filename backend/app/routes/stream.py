"""
视频流相关路由 - 单摄像头模式
支持 RTSP 视频流和本地视频文件检测
"""
from flask import Blueprint, request, jsonify, Response
import cv2
import numpy as np
from datetime import datetime
import logging

from app.services.stream_service import stream_service
from app.services.detector_service import detector
from app.utils.response_util import make_response_data

logger = logging.getLogger(__name__)

stream_bp = Blueprint('stream', __name__)


@stream_bp.route('/api/stream/start', methods=['POST'])
def start_stream():
    """
    启动视频流检测

    Request Body:
        source: 视频源（RTSP地址或视频文件路径）
        location: 位置描述
        source_type: 视频源类型 ('rtsp' 或 'file')

    Returns:
        JSON: 启动结果
    """
    try:
        data = request.get_json() or {}
        source = data.get('source')
        location = data.get('location')
        source_type = data.get('source_type')

        success = stream_service.start_stream(source, location, source_type)
        if success:
            return jsonify(make_response_data(message="视频流已启动"))
        else:
            return jsonify(make_response_data(message="启动失败或流已存在", code=400)), 400
    except Exception as e:
        logger.error(f"启动视频流失败: {e}")
        return jsonify(make_response_data(message=f"启动失败: {e}", code=500)), 500


@stream_bp.route('/api/stream/stop', methods=['POST'])
def stop_stream():
    """
    停止视频流检测

    Returns:
        JSON: 停止结果
    """
    try:
        success = stream_service.stop_stream()
        return jsonify(make_response_data(message="视频流已停止" if success else "视频流未运行"))
    except Exception as e:
        logger.error(f"停止视频流失败: {e}")
        return jsonify(make_response_data(message=f"停止失败: {e}", code=500)), 500


@stream_bp.route('/api/stream/status', methods=['GET'])
def get_stream_status():
    """
    获取视频流状态

    Returns:
        JSON: 流状态信息
    """
    try:
        status = stream_service.get_stream_status()
        return jsonify(make_response_data(data=status))
    except Exception as e:
        logger.error(f"获取流状态失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@stream_bp.route('/api/stream/frame', methods=['GET'])
def get_stream_frame():
    """
    获取最新帧图像（带检测框）

    Returns:
        Response: JPEG 图像
    """
    try:
        frame = stream_service.get_latest_frame()
        if frame is None:
            return jsonify(make_response_data(message="流未启动", code=404)), 404

        detections = stream_service.get_latest_detections()
        annotated_frame = detector.draw_detections(frame, detections)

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


@stream_bp.route('/api/stream/detections', methods=['GET'])
def get_stream_detections():
    """
    获取最新检测结果

    Returns:
        JSON: 检测结果列表
    """
    try:
        detections = stream_service.get_latest_detections()
        return jsonify(make_response_data(data=detections))
    except Exception as e:
        logger.error(f"获取检测结果失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@stream_bp.route('/api/stream/feed', methods=['GET'])
def get_stream_feed():
    """
    获取MJPEG视频流（用于前端img标签显示）

    Returns:
        Response: MJPEG流
    """
    def generate_frames():
        while True:
            try:
                frame = stream_service.get_latest_frame()
                if frame is not None:
                    detections = stream_service.get_latest_detections()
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
        status = stream_service.get_stream_status()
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


@stream_bp.route('/api/camera', methods=['GET'])
def get_camera():
    """
    获取摄像头信息

    Returns:
        JSON: 摄像头信息
    """
    try:
        camera = stream_service.get_camera_info()
        return jsonify(make_response_data(data=camera))
    except Exception as e:
        logger.error(f"获取摄像头信息失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@stream_bp.route('/api/camera', methods=['PUT'])
def update_camera():
    """
    更新摄像头配置

    Request Body:
        rtsp_url: RTSP 地址或文件路径（可选）
        location: 位置描述（可选）
        source_type: 视频源类型 'rtsp' 或 'file'（可选）

    Returns:
        JSON: 更新结果
    """
    try:
        data = request.get_json()
        rtsp_url = data.get('rtsp_url')
        location = data.get('location')
        source_type = data.get('source_type')

        success = stream_service.update_camera(rtsp_url, location, source_type)
        if success:
            return jsonify(make_response_data(message="摄像头配置更新成功"))
        else:
            return jsonify(make_response_data(message="更新失败", code=400)), 400
    except Exception as e:
        logger.error(f"更新摄像头配置失败: {e}")
        return jsonify(make_response_data(message=f"更新失败: {e}", code=500)), 500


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
        backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        videos_dir = os.path.join(backend_dir, 'videos')
        
        directory = request.args.get('directory')
        if directory is None:
            directory = videos_dir

        if not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)
            return jsonify(make_response_data(data=[]))

        video_extensions = {'.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv'}
        video_files = []

        for filename in os.listdir(directory):
            ext = os.path.splitext(filename)[1].lower()
            if ext in video_extensions:
                filepath = os.path.join(directory, filename)
                rel_path = os.path.relpath(filepath, backend_dir)
                video_files.append({
                    'name': filename,
                    'path': rel_path.replace('\\', '/'),
                    'size': os.path.getsize(filepath),
                    'modified_time': datetime.fromtimestamp(os.path.getmtime(filepath)).isoformat()
                })

        return jsonify(make_response_data(data=video_files))
    except Exception as e:
        logger.error(f"列出视频文件失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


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
