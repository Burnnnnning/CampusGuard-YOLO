import http from './index';

export function startStream(source, location, sourceType = 'file') {
    return http.post('/stream/start', {
        source: source,
        location: location,
        source_type: sourceType
    });
}

export function stopStream() {
    return http.post('/stream/stop');
}

export function getStreamStatus() {
    return http.get('/stream/status');
}

export function getStreamUrl() {
    const baseUrl = import.meta.env.VITE_API_BASE_URL?.replace('/api', '') || 'http://localhost:5000';
    return `${baseUrl}/api/stream/feed`;
}

export function getStreamFrameUrl() {
    const baseUrl = import.meta.env.VITE_API_BASE_URL?.replace('/api', '') || 'http://localhost:5000';
    return `${baseUrl}/api/stream/frame`;
}

export function getStreamDetections() {
    return http.get('/stream/detections');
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

export function getCamera() {
    return http.get('/camera');
}

export function updateCamera(data) {
    return http.put('/camera', data);
}
