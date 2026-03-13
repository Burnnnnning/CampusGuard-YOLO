"""
API模块 - 对外提供的RESTful接口
"""
from flask import Blueprint, request, Response, jsonify
import cv2
import time
from app.core.stream import get_stream_manager
from app.database.db import get_database
from app.config import ANOMALY_CLASSES

# 创建蓝图
api_bp = Blueprint('api', __name__)

# 流管理器和数据库实例
stream_manager = get_stream_manager()
database = get_database()


def _generate_mjpeg(camera_id: int):
    """生成MJPEG视频流"""
    processor = stream_manager.get_stream(camera_id)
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


# ========== 视频流相关接口 ==========

@api_bp.route('/stream/start', methods=['POST'])
def start_stream():
    """启动视频流检测

    Request: {"camera_id": 1, "rtsp_url": "rtsp://...", "location": "教学楼"}
    """
    data = request.get_json()
    camera_id = data.get('camera_id')
    rtsp_url = data.get('rtsp_url')
    location = data.get('location')

    if not camera_id or not rtsp_url:
        return jsonify({'code': 400, 'message': '缺少camera_id或rtsp_url'})

    # 定义异常回调函数
    def on_anomaly(frame, anomaly_info):
        """检测到异常时的处理"""
        from app.core.detector import get_detector
        from app.config import SCREENSHOT_DIR

        # 保存截图
        detector = get_detector()
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        screenshot_path = f"{SCREENSHOT_DIR}/cam{camera_id}_{timestamp}.jpg"
        cv2.imwrite(screenshot_path, detector.draw_results(frame, [anomaly_info]))

        # 保存到数据库
        database.save_event(
            camera_id=camera_id,
            anomaly_type=anomaly_info['anomaly_type'],
            confidence=anomaly_info['confidence'],
            location=location,
            screenshot_path=screenshot_path
        )

        print(f"[告警] 摄像头{camera_id} 检测到{anomaly_info['anomaly_type']}")

    success = stream_manager.start_stream(camera_id, rtsp_url, on_anomaly)

    if success:
        return jsonify({'code': 200, 'message': '视频流启动成功'})
    else:
        return jsonify({'code': 400, 'message': '视频流已存在'})


@api_bp.route('/stream/<int:camera_id>/stop', methods=['POST'])
def stop_stream(camera_id: int):
    """停止视频流"""
    success = stream_manager.stop_stream(camera_id)
    if success:
        return jsonify({'code': 200, 'message': '视频流停止成功'})
    return jsonify({'code': 400, 'message': '视频流不存在'})


@api_bp.route('/stream/<int:camera_id>/feed', methods=['GET'])
def stream_feed(camera_id: int):
    """获取MJPEG视频流"""
    processor = stream_manager.get_stream(camera_id)
    if not processor:
        return jsonify({'code': 400, 'message': '视频流未启动'})

    return Response(_generate_mjpeg(camera_id),
                   mimetype='multipart/x-mixed-replace; boundary=frame')


@api_bp.route('/stream/status', methods=['GET'])
def stream_status():
    """获取所有视频流状态"""
    stats = stream_manager.get_all_stats()
    return jsonify({'code': 200, 'data': stats})


# ========== 异常事件相关接口 ==========

@api_bp.route('/events', methods=['GET'])
def get_events():
    """查询异常事件

    Query: camera_id, anomaly_type, start_time, end_time, limit
    """
    camera_id = request.args.get('camera_id', type=int)
    anomaly_type = request.args.get('anomaly_type')
    start_time = request.args.get('start_time')
    end_time = request.args.get('end_time')
    limit = request.args.get('limit', 100, type=int)

    events = database.query_events(
        camera_id=camera_id,
        anomaly_type=anomaly_type,
        start_time=start_time,
        end_time=end_time,
        limit=limit
    )

    return jsonify({'code': 200, 'data': events})


@api_bp.route('/events/<int:event_id>', methods=['GET'])
def get_event(event_id: int):
    """获取单个事件详情"""
    event = database.get_event(event_id)
    if event:
        return jsonify({'code': 200, 'data': event})
    return jsonify({'code': 404, 'message': '事件不存在'})


# ========== 系统相关接口 ==========

@api_bp.route('/info', methods=['GET'])
def get_info():
    """获取系统信息"""
    return jsonify({
        'code': 200,
        'data': {
            'anomaly_types': ANOMALY_CLASSES,
            'active_streams': len(stream_manager.streams),
            'total_events': len(database.query_events(limit=99999))
        }
    })


@api_bp.route('/health', methods=['GET'])
def health_check():
    """健康检查"""
    return jsonify({'code': 200, 'status': 'ok'})
