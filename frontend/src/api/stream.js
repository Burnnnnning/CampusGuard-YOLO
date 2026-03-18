import http from './index';

/**
 * 获取所有视频流列表
 * @returns {Promise}
 */
export function getAllStreams() {
    return http.get('/streams');
}

/**
 * 获取指定摄像头信息
 * @param {number} cameraId 摄像头ID
 * @returns {Promise}
 */
export function getStream(cameraId) {
    return http.get(`/streams/${cameraId}`);
}

/**
 * 启动视频检测
 * @param {number} cameraId 摄像头ID
 * @param {string} source RTSP地址或视频文件路径
 * @param {string} location 位置描述
 * @param {boolean} isVideoFile 是否为视频文件
 * @returns {Promise}
 */
export function startStream(cameraId, source, location, isVideoFile = false) {
    return http.post(`/streams/${cameraId}/start`, {
        source: source,
        location: location,
        is_video_file: isVideoFile
    });
}

/**
 * 停止视频流
 * @param {number} cameraId 摄像头ID
 * @returns {Promise}
 */
export function stopStream(cameraId) {
    return http.post(`/streams/${cameraId}/stop`);
}

/**
 * 获取视频流URL（用于img标签播放MJPEG流）
 * @param {number} cameraId 摄像头ID
 * @returns {string} MJPEG流地址
 */
export function getStreamUrl(cameraId) {
    const baseUrl = import.meta.env.VITE_API_BASE_URL?.replace('/api', '') || 'http://localhost:5000';
    return `${baseUrl}/api/streams/${cameraId}/feed`;
}

/**
 * 获取视频文件流URL（用于img标签播放MJPEG流）
 * @param {string} videoName 视频文件名
 * @param {number} cameraId 摄像头ID
 * @returns {string} MJPEG流地址
 */
export function getVideoFeedUrl(videoName, cameraId = 0) {
    const baseUrl = import.meta.env.VITE_API_BASE_URL?.replace('/api', '') || 'http://localhost:5000';
    return `${baseUrl}/api/streams/${cameraId}/feed`;
}

/**
 * 获取指定摄像头的流状态
 * @param {number} cameraId 摄像头ID
 * @returns {Promise}
 */
export function getStreamStatus(cameraId) {
    return http.get(`/streams/${cameraId}/status`);
}

/**
 * 获取所有视频流状态
 * @returns {Promise}
 */
export function getAllStreamStatus() {
    return http.get('/streams/status');
}

/**
 * 获取指定摄像头的最新帧图像
 * @param {number} cameraId 摄像头ID
 * @returns {string} 图像URL
 */
export function getStreamFrameUrl(cameraId) {
    const baseUrl = import.meta.env.VITE_API_BASE_URL?.replace('/api', '') || 'http://localhost:5000';
    return `${baseUrl}/api/streams/${cameraId}/frame`;
}

/**
 * 获取指定摄像头的检测结果
 * @param {number} cameraId 摄像头ID
 * @returns {Promise}
 */
export function getStreamDetections(cameraId) {
    return http.get(`/streams/${cameraId}/detections`);
}

/**
 * 列出可用视频文件
 * @param {string} directory 可选，指定目录路径
 * @returns {Promise}
 */
export function listVideoFiles(directory = null) {
    return http.get('/streams/videos/list', { params: { directory } });
}

/**
 * 获取指定视频的检测到的异常
 * @param {number} cameraId 摄像头ID
 * @returns {Promise}
 */
export function getVideoAnomalies(cameraId) {
    return http.get(`/streams/videos/${cameraId}/anomalies`);
}

/**
 * 获取模型类别信息
 * @returns {Promise}
 */
export function getModelClasses() {
    return http.get('/detect/classes');
}

/**
 * 添加摄像头
 * @param {number} cameraId 摄像头ID
 * @param {string} rtspUrl RTSP地址
 * @param {string} location 位置描述
 * @returns {Promise}
 */
export function addCamera(cameraId, rtspUrl, location = '') {
    return http.post('/cameras', {
        camera_id: cameraId,
        rtsp_url: rtspUrl,
        location: location
    });
}

/**
 * 更新摄像头信息
 * @param {number} cameraId 摄像头ID
 * @param {Object} data 更新数据
 * @returns {Promise}
 */
export function updateCamera(cameraId, data) {
    return http.put(`/cameras/${cameraId}`, data);
}

/**
 * 删除摄像头
 * @param {number} cameraId 摄像头ID
 * @returns {Promise}
 */
export function deleteCamera(cameraId) {
    return http.delete(`/cameras/${cameraId}`);
}

/**
 * 对本地视频文件进行检测
 * @param {string} videoPath 视频文件路径
 * @returns {Promise}
 */
export function detectVideoFile(videoPath) {
    return http.post('/detect/video', { video_path: videoPath });
}

/**
 * 设置检测置信度阈值
 * @param {number} threshold 置信度阈值 (0-1)
 * @returns {Promise}
 */
export function setConfidenceThreshold(threshold) {
    return http.put('/detect/threshold', { threshold });
}
