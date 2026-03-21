import http from './index';

export function startStream(source, location, sourceType = 'file', cameraId = null) {
    return http.post('/stream/start', {
        source: source,
        location: location,
        source_type: sourceType,
        camera_id: cameraId
    });
}

export function stopStream(cameraId = null) {
    return http.post('/stream/stop', { camera_id: cameraId });
}

export function getStreamStatus(cameraId = null) {
    return http.get('/stream/status', { params: { camera_id: cameraId } });
}

export function getStreamUrl(cameraId = null) {
    const baseUrl = import.meta.env.VITE_API_BASE_URL?.replace('/api', '') || 'http://localhost:5000';
    const url = `${baseUrl}/api/stream/feed`;
    return cameraId ? `${url}?camera_id=${cameraId}` : url;
}

export function getStreamFrameUrl(cameraId = null) {
    const baseUrl = import.meta.env.VITE_API_BASE_URL?.replace('/api', '') || 'http://localhost:5000';
    const url = `${baseUrl}/api/stream/frame`;
    return cameraId ? `${url}?camera_id=${cameraId}` : url;
}

export function getStreamDetections(cameraId = null) {
    return http.get('/stream/detections', { params: { camera_id: cameraId } });
}

export function listVideoFiles(directory = null) {
    return http.get('/streams/videos/list', { params: { directory } });
}

export function getModelClasses() {
    return http.get('/detect/classes');
}

export function setConfidenceThreshold(threshold) {
    return http.put('/detect/threshold', { threshold });
}

export function getCameras() {
    return http.get('/cameras');
}

export function getCamera(cameraId) {
    return http.get(`/cameras/${cameraId}`);
}

export function createCamera(data) {
    return http.post('/cameras', data);
}

export function updateCamera(cameraId, data) {
    return http.put(`/cameras/${cameraId}`, data);
}

export function deleteCamera(cameraId) {
    return http.delete(`/cameras/${cameraId}`);
}
