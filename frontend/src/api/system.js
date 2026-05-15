import http from './index';

export function healthCheck() {
    return http.get('/system/health');
}
