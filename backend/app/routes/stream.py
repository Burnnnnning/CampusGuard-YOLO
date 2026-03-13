"""
视频流相关路由
"""
from flask import Blueprint, request, jsonify, Response
import cv2
import time
from datetime import datetime

from app.services.stream_service import StreamService
from app.services.event_service import EventService
from app.services.detector_service import get_detector
from app.config import Config
from app.utils import make_response_data, make_response_error

stream_bp = Blueprint('stream', __name__)

stream_service = StreamService()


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
    cv2.imwrite(screenshot_path, detector.draw_results(frame, [anomaly_info]))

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
    启动视频流检测

    Request Body:
        {
            "camera_id": 1,
            "rtsp_url": "rtsp://...",
            "location": "教学楼"
        }
    """
    try:
        data = request.get_json()
        camera_id = data.get('camera_id')
        rtsp_url = data.get('rtsp_url')
        location = data.get('location')

        if not camera_id or not rtsp_url:
            return jsonify(make_response_error(400, '缺少camera_id或rtsp_url'))

        success = stream_service.start_stream(camera_id, rtsp_url, location, _on_anomaly)

        if success:
            return jsonify(make_response_data(message='视频流启动成功'))
        else:
            return jsonify(make_response_error(400, '视频流已存在或启动失败'))

    except Exception as e:
        return jsonify(make_response_error(500, '启动视频流失败', str(e)))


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
            return jsonify(make_response_data(message='视频流停止成功'))
        else:
            return jsonify(make_response_error(400, '视频流不存在'))

    except Exception as e:
        return jsonify(make_response_error(500, '停止视频流失败', str(e)))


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
