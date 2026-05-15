"""
视频流相关路由 - 多摄像头模式
支持 RTSP 视频流和本地视频文件检测
"""
from flask import Blueprint, request, jsonify, Response
import cv2
from datetime import datetime
import logging
import time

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
        camera_id: 摄像头ID

    Returns:
        JSON: 启动结果
    """
    try:
        data = request.get_json() or {}
        source = data.get('source')
        location = data.get('location')
        source_type = data.get('source_type')
        camera_id = data.get('camera_id')

        success = stream_service.start_stream(source, location, source_type, camera_id)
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

    Request Body:
        camera_id: 摄像头ID（可选，不传则停止所有）

    Returns:
        JSON: 停止结果
    """
    try:
        data = request.get_json() or {}
        camera_id = data.get('camera_id')

        success = stream_service.stop_stream(camera_id)
        return jsonify(make_response_data(message="视频流已停止" if success else "视频流未运行"))
    except Exception as e:
        logger.error(f"停止视频流失败: {e}")
        return jsonify(make_response_data(message=f"停止失败: {e}", code=500)), 500


@stream_bp.route('/api/stream/status', methods=['GET'])
def get_stream_status():
    """
    获取视频流状态

    Query Parameters:
        camera_id: 摄像头ID（可选）

    Returns:
        JSON: 流状态信息
    """
    try:
        camera_id = request.args.get('camera_id', type=int)
        status = stream_service.get_stream_status(camera_id)
        return jsonify(make_response_data(data=status))
    except Exception as e:
        logger.error(f"获取流状态失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@stream_bp.route('/api/stream/frame', methods=['GET'])
def get_stream_frame():
    """
    获取最新帧图像（带检测框）

    Query Parameters:
        camera_id: 摄像头ID（可选）

    Returns:
        Response: JPEG 图像
    """
    try:
        camera_id = request.args.get('camera_id', type=int)
        frame = stream_service.get_latest_frame(camera_id)
        if frame is None:
            return jsonify(make_response_data(message="流未启动", code=404)), 404

        detections = stream_service.get_latest_detections(camera_id)
        annotated_frame = detector.draw_detections(frame, detections, camera_id)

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

    Query Parameters:
        camera_id: 摄像头ID（可选）

    Returns:
        JSON: 检测结果列表
    """
    try:
        camera_id = request.args.get('camera_id', type=int)
        detections = stream_service.get_latest_detections(camera_id)
        return jsonify(make_response_data(data=detections))
    except Exception as e:
        logger.error(f"获取检测结果失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500


@stream_bp.route('/api/stream/feed', methods=['GET'])
def get_stream_feed():
    """
    获取MJPEG视频流（用于前端img标签显示）

    Query Parameters:
        camera_id: 摄像头ID（可选）

    Returns:
        Response: MJPEG流
    """
    camera_id = request.args.get('camera_id', type=int)

    def generate_frames():
        last_frame_time = 0
        target_fps = 30  # 提高目标帧率
        frame_interval = 1.0 / target_fps
        frame_count = 0
        start_time = time.time()
        
        while True:
            try:
                current_time = time.time()
                elapsed = current_time - last_frame_time
                
                if elapsed < frame_interval:
                    time.sleep(frame_interval - elapsed)
                
                frame = stream_service.get_latest_frame(camera_id)
                if frame is not None:
                    detections = stream_service.get_latest_detections(camera_id)
                    annotated_frame = detector.draw_detections(frame, detections, camera_id)
                    
                    # 优化JPEG编码参数
                    encode_params = [cv2.IMWRITE_JPEG_QUALITY, 70]  # 降低质量以提升编码速度
                    ret, buffer = cv2.imencode('.jpg', annotated_frame, encode_params)
                    if ret:
                        last_frame_time = time.time()
                        frame_count += 1
                        
                        # 每5秒记录一次编码性能
                        if frame_count % 150 == 0:
                            elapsed_total = time.time() - start_time
                            avg_fps = frame_count / elapsed_total
                            logger.info(f"摄像头 {camera_id} MJPEG编码帧率: {avg_fps:.1f} FPS, 质量: 70%")
                        
                        yield (b'--frame\r\n'
                               b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
                else:
                    time.sleep(0.01)  # 减少等待时间
            except Exception as e:
                logger.error(f"生成视频帧失败: {e}")
                time.sleep(0.05)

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
                'Access-Control-Allow-Origin': '*',
                'Connection': 'keep-alive'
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


@stream_bp.route('/api/detect/toggle', methods=['POST'])
def toggle_detection():
    """
    切换YOLO检测开关

    Request Body:
        enabled: 是否启用检测（可选，不传则切换状态）

    Returns:
        JSON: 当前检测启用状态
    """
    try:
        data = request.get_json() or {}
        enabled = data.get('enabled')

        current_status = stream_service.toggle_detection(enabled)
        status_text = "已启用" if current_status else "已关闭"

        return jsonify(make_response_data(
            data={'detection_enabled': current_status},
            message=f"YOLO检测{status_text}"
        ))
    except Exception as e:
        logger.error(f"切换检测状态失败: {e}")
        return jsonify(make_response_data(message=f"切换失败: {e}", code=500)), 500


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
