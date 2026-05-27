"""
视频流相关路由 - 多摄像头模式
支持 RTSP 视频流和本地视频文件检测
"""

# Flask 蓝图、请求解析与响应工具
from flask import Blueprint, request, jsonify, Response
import cv2
from datetime import datetime
import logging
import time

# 业务服务层：视频流管理与 YOLO 检测器
from app.services.stream_service import stream_service
from app.services.detector_service import detector
# 统一业务响应格式封装
from app.utils.response_util import make_response_data

# 本模块日志记录器
logger = logging.getLogger(__name__)

# 创建视频流蓝图，URL 前缀统一以 /api/stream 开头
stream_bp = Blueprint('stream', __name__)

# 主界面进行视频流启动操作时调用
@stream_bp.route('/api/stream/start', methods=['POST'])
def start_stream():
    """
    启动视频流检测，传入摄像头参数

    Request Body:
        source: 视频源（RTSP地址或视频文件路径）
        location: 位置描述
        source_type: 视频源类型 ('rtsp' 或 'file')
        camera_id: 摄像头ID

    Returns:
        JSON: 启动结果
    """
    try:
        # 解析 POST 请求体，获取视频流启动参数
        data = request.get_json() or {}
        source = data.get('source')
        location = data.get('location')
        source_type = data.get('source_type')
        camera_id = data.get('camera_id')

        # 调用服务层启动视频流
        success = stream_service.start_stream(source, location, source_type, camera_id)
        if success:
            return jsonify(make_response_data(message="视频流已启动"))
        else:
            return jsonify(make_response_data(message="启动失败或流已存在", code=400)), 400
    except Exception as e:
        logger.error(f"启动视频流失败: {e}")
        return jsonify(make_response_data(message=f"启动失败: {e}", code=500)), 500

# 主界面进行视频流停止操作时调用
@stream_bp.route('/api/stream/stop', methods=['POST'])
def stop_stream():
    """
    停止视频流检测，传入摄像头ID

    Request Body:
        camera_id: 摄像头ID（可选，不传则停止所有）

    Returns:
        JSON: 停止结果
    """
    try:
        # 解析 POST 请求体，获取要停止的摄像头 ID
        data = request.get_json() or {}
        camera_id = data.get('camera_id')

        # 调用服务层停止视频流
        success = stream_service.stop_stream(camera_id)
        return jsonify(make_response_data(message="视频流已停止" if success else "视频流未运行"))
    except Exception as e:
        logger.error(f"停止视频流失败: {e}")
        return jsonify(make_response_data(message=f"停止失败: {e}", code=500)), 500

# 轮询查询视频流状态和帧率
@stream_bp.route('/api/stream/status', methods=['GET'])
def get_stream_status():
    """
    获取视频流状态，传入摄像头ID（可选）

    Query Parameters:
        camera_id: 摄像头ID（可选）

    Returns:
        JSON: 流状态信息
    """
    try:
        # 从查询参数中解析可选的摄像头 ID
        camera_id = request.args.get('camera_id', type=int)
        # 调用服务层查询流状态，返回 list 或 dict
        status = stream_service.get_stream_status(camera_id)
        return jsonify(make_response_data(data=status))
    except Exception as e:
        logger.error(f"获取流状态失败: {e}")
        return jsonify(make_response_data(message=f"获取失败: {e}", code=500)), 500

# <img>标签不断刷新显示视频流，用于前端监控页面
@stream_bp.route('/api/stream/feed', methods=['GET'])
def get_stream_feed():
    """
    获取MJPEG视频流（用于前端img标签显示）

    Query Parameters:
        camera_id: 摄像头ID（可选）

    Returns:
        Response: MJPEG流
    """
    # 从查询参数中解析可选的摄像头 ID
    camera_id = request.args.get('camera_id', type=int)

    # 生成器函数，持续读取帧、绘制检测框、编码为 JPEG 输出
    def generate_frames():
        """MJPEG 帧生成器：持续读取帧、绘制检测框、编码为 JPEG 输出"""
        last_frame_time = 0
        target_fps = 30
        frame_interval = 1.0 / target_fps
        frame_count = 0
        start_time = time.time()

        while True:
            try:
                # 帧率控制：距上一帧时间不足则等待
                current_time = time.time()
                elapsed = current_time - last_frame_time

                if elapsed < frame_interval:
                    time.sleep(frame_interval - elapsed)

                # 从服务层取最新帧
                frame = stream_service.get_latest_frame(camera_id)
                if frame is not None:
                    # 获取检测结果并绘制到帧上
                    detections = stream_service.get_latest_detections(camera_id)
                    annotated_frame = detector.draw_detections(frame, detections, camera_id)

                    # JPEG 编码，质量 70% 以降低带宽占用
                    encode_params = [cv2.IMWRITE_JPEG_QUALITY, 70]
                    ret, buffer = cv2.imencode('.jpg', annotated_frame, encode_params)
                    if ret:
                        last_frame_time = time.time()
                        frame_count += 1

                        # 每 150 帧输出一次编码性能日志（约 5 秒）
                        if frame_count % 150 == 0:
                            elapsed_total = time.time() - start_time
                            avg_fps = frame_count / elapsed_total
                            logger.info(f"摄像头 {camera_id} MJPEG编码帧率: {avg_fps:.1f} FPS, 质量: 70%")

                        # MJPEG 帧分隔格式：--frame + Content-Type + 二进制数据
                        yield (b'--frame\r\n'
                               b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
                else:
                    # 暂无帧可用，短暂等待后重试
                    time.sleep(0.01)
            except Exception as e:
                logger.error(f"生成视频帧失败: {e}")
                time.sleep(0.05)

    try:
        # 先检查流是否已启动，未启动则返回 404
        status = stream_service.get_stream_status(camera_id)
        if not status or not status.get('is_running'):
            return jsonify(make_response_data(message="流未启动", code=404)), 404

        # 返回 multipart 响应，持续输出 MJPEG 帧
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

# 切换 YOLO 检测开关，是否启用YOLO检测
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
        # 解析 POST 请求体，获取检测开关状态
        data = request.get_json() or {}
        enabled = data.get('enabled')

        # 调用服务层切换检测状态，不传 enabled 则反转当前状态
        # current_status的属性为Bool类型，根据当前状态判断是否启用或关闭
        current_status = stream_service.toggle_detection(enabled)
        status_text = "已启用" if current_status else "已关闭"

        return jsonify(make_response_data(
            data={'detection_enabled': current_status},
            message=f"YOLO检测{status_text}"
        ))
    except Exception as e:
        logger.error(f"切换检测状态失败: {e}")
        return jsonify(make_response_data(message=f"切换失败: {e}", code=500)), 500

