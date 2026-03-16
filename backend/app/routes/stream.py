"""
视频流相关路由
支持 RTSP 视频流和本地视频文件检测
"""
from flask import Blueprint, request, jsonify, Response
import cv2
import time
import os
from datetime import datetime

from app.services.stream_service import StreamService
from app.services.event_service import EventService
from app.services.detector_service import get_detector, get_model_classes, get_anomaly_classes, get_normal_classes
from app.config import Config
from app.utils import make_response_data, make_response_error

stream_bp = Blueprint('stream', __name__)

stream_service = StreamService()

VIDEO_EXTENSIONS = ['.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv']


def _generate_mjpeg(camera_id: int):
    """生成 MJPEG 视频流"""
    processor = stream_service.get_stream(camera_id)
    if not processor:
        return

    try:
        while True:
            frame = processor.get_annotated_frame()
            if frame is not None:
                _, buffer = cv2.imencode('.jpg', frame)
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            else:
                time.sleep(0.033)
    except GeneratorExit:
        pass


def _on_anomaly(frame, anomaly_info):
    """检测到异常时的处理"""
    detector = get_detector()
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    screenshot_path = f"{Config.SCREENSHOT_DIR}/cam{anomaly_info['camera_id']}_{timestamp}.jpg"

    # 构造检测结果用于绘制
    result_data = {
        'label': anomaly_info.get('anomaly_type', 'unknown'),
        'confidence': anomaly_info.get('confidence', 0),
        'bbox': anomaly_info.get('bbox', [])
    }

    cv2.imwrite(screenshot_path, detector.draw_results(frame, [result_data]))

    # 保存到数据库
    EventService.save_event(
        camera_id=anomaly_info['camera_id'],
        anomaly_type=anomaly_info['anomaly_type'],
        confidence=anomaly_info['confidence'],
        location=anomaly_info['location'],
        screenshot_path=screenshot_path
    )

    print(f"[告警] 摄像头{anomaly_info['camera_id']} 检测到{anomaly_info['anomaly_type']}")


@stream_bp.route('/start', methods=['POST'])
def start_stream():
    """
    启动视频检测（支持 RTSP 视频流和本地视频文件）

    Request Body:
        {
            "camera_id": 1,
            "source": "rtsp://..." 或 "D:/path/to/video.mp4",
            "location": "教学楼",
            "is_video_file": false
        }
    """
    try:
        data = request.get_json()
        camera_id = data.get('camera_id')
        source = data.get('source')
        location = data.get('location')
        is_video_file = data.get('is_video_file', False)

        if not camera_id or not source:
            return jsonify(make_response_error(400, '缺少camera_id或source'))

        if is_video_file:
            # 视频文件检测
            if not os.path.exists(source):
                return jsonify(make_response_error(400, '视频文件不存在'))

            # 检查文件扩展名
            ext = os.path.splitext(source)[1].lower()
            if ext not in VIDEO_EXTENSIONS:
                return jsonify(make_response_error(400, '不支持的视频格式'))

            print(f"[路由] 启动视频文件检测: {source}")

        success = stream_service.start_stream(
            camera_id=camera_id,
            source=source,
            location=location,
            on_anomaly=_on_anomaly,
            is_video_file=is_video_file
        )

        if success:
            return jsonify(make_response_data(message='启动成功'))
        else:
            return jsonify(make_response_error(400, '启动失败，可能已存在或超过最大数量'))

    except Exception as e:
        return jsonify(make_response_error(500, '启动失败', str(e)))


@stream_bp.route('/<int:camera_id>/stop', methods=['POST'])
def stop_stream(camera_id: int):
    """
    停止视频流

    URL Param:
        camera_id: 摄像头ID
    """
    try:
        success = stream_service.stop_stream(camera_id)

        if success:
            return jsonify(make_response_data(message='停止成功'))
        else:
            return jsonify(make_response_error(400, '视频流不存在'))

    except Exception as e:
        return jsonify(make_response_error(500, '停止失败', str(e)))


@stream_bp.route('/<int:camera_id>/feed', methods=['GET'])
def stream_feed(camera_id: int):
    """
    获取 MJPEG 视频流

    URL Param:
        camera_id: 摄像头ID
    """
    processor = stream_service.get_stream(camera_id)
    if not processor:
        return jsonify(make_response_error(400, '视频流未启动'))

    return Response(_generate_mjpeg(camera_id),
                   mimetype='multipart/x-mixed-replace; boundary=frame')


@stream_bp.route('/<int:camera_id>/status', methods=['GET'])
def get_stream_status(camera_id: int):
    """
    获取指定摄像头的状态

    URL Param:
        camera_id: 摄像头ID
    """
    try:
        processor = stream_service.get_stream(camera_id)
        if not processor:
            return jsonify(make_response_error(400, '视频流不存在'))

        stats = processor.get_stats()
        return jsonify(make_response_data(data=stats))

    except Exception as e:
        return jsonify(make_response_error(500, '获取状态失败', str(e)))


@stream_bp.route('/status', methods=['GET'])
def stream_status():
    """
    获取所有视频流状态
    """
    try:
        stats = stream_service.get_all_stats()
        return jsonify(make_response_data(data=stats))

    except Exception as e:
        return jsonify(make_response_error(500, '获取流状态失败', str(e)))


@stream_bp.route('/videos/list', methods=['GET'])
def list_videos():
    """
    列出项目目录中的视频文件

    Query Param:
        directory: 可选，指定目录路径
    """
    try:
        directory = request.args.get('directory') or os.path.join(os.path.dirname(__file__), '..', '..')

        videos = []
        for filename in os.listdir(directory):
            ext = os.path.splitext(filename)[1].lower()
            if ext in VIDEO_EXTENSIONS:
                filepath = os.path.join(directory, filename)
                videos.append({
                    'filename': filename,
                    'path': filepath,
                    'size': os.path.getsize(filepath),
                    'modified': os.path.getmtime(filepath)
                })

        return jsonify(make_response_data(data=videos, message=f'找到 {len(videos)} 个视频文件'))

    except Exception as e:
        return jsonify(make_response_error(500, '列出视频文件失败', str(e)))


@stream_bp.route('/videos/<int:camera_id>/anomalies', methods=['GET'])
def get_video_anomalies(camera_id: int):
    """
    获取指定视频的检测到的异常

    URL Param:
        camera_id: 摄像头ID
    """
    try:
        processor = stream_service.get_stream(camera_id)
        if not processor:
            return jsonify(make_response_error(400, '视频流不存在'))

        if not processor.is_video_file:
            return jsonify(make_response_error(400, '该摄像头不是视频文件模式'))

        anomalies = processor.get_detected_anomalies()
        return jsonify(make_response_data(data={
            'total_anomalies': len(anomalies),
            'anomalies': anomalies
        }, message=f'检测到 {len(anomalies)} 个异常事件'))

    except Exception as e:
        return jsonify(make_response_error(500, '获取异常失败', str(e)))


@stream_bp.route('/model/classes', methods=['GET'])
def get_model_classes_info():
    """
    获取模型的所有类别信息

    Returns:
        {
            "all_classes": {"fall down": "摔倒", "stand person": "站立人员"},
            "anomaly_classes": {"fall down": "摔倒"},
            "normal_classes": {"stand person": "站立人员"},
            "class_count": 2
        }
    """
    try:
        return jsonify(make_response_data(data={
            'all_classes': get_model_classes(),
            'anomaly_classes': get_anomaly_classes(),
            'normal_classes': get_normal_classes(),
            'class_count': len(get_model_classes())
        }, message='获取模型类别信息成功'))
    except Exception as e:
        return jsonify(make_response_error(500, '获取模型类别信息失败', str(e)))


@stream_bp.route('/videos/<int:camera_id>/play', methods=['GET'])
def play_video(camera_id: int):
    """
    播放视频文件（原始视频，不带检测标注）

    URL Param:
        camera_id: 摄像头ID

    Returns:
        视频流（原始视频）
    """
    try:
        processor = stream_service.get_stream(camera_id)
        if not processor:
            return jsonify(make_response_error(400, '视频流不存在'))
        
        if not processor.is_video_file:
            return jsonify(make_response_error(400, '该摄像头不是视频文件模式'))
        
        return Response(_generate_video_stream(camera_id),
                       mimetype='multipart/x-mixed-replace; boundary=frame')
    except Exception as e:
        return jsonify(make_response_error(500, '播放失败', str(e)))


def _generate_video_stream(camera_id: int):
    """生成原始视频流（不带检测标注）"""
    processor = stream_service.get_stream(camera_id)
    if not processor:
        return
    
    cap = processor.cap
    if not cap:
        return
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            _, buffer = cv2.imencode('.jpg', frame)
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
    except GeneratorExit:
        pass
    finally:
        pass
