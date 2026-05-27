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

export function getCameras(params = {}) {
    return http.get('/cameras', { params });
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

export function toggleDetection(enabled = null) {
    const data = {};
    if (enabled !== null) {
        data.enabled = enabled;
    }
    return http.post('/detect/toggle', data);
}
