import axios from 'axios';

const http = axios.create({
    baseURL: '/api',
    timeout: 60000
});


http.interceptors.request.use(config => {
    if (!config.headers['Content-Type']) {
        if (config.method === 'post' && config.data instanceof FormData) {
            config.headers['Content-Type'] = 'multipart/form-data';
        } else {
            config.headers['Content-Type'] = 'application/json;charset=utf-8';
        }
    }
    return config;
}, error => {
    console.error('请求错误:', error);
    return Promise.reject(error);
});

http.interceptors.response.use(
    response => {
        let res = response.data;
        if (response.config.responseType === 'blob') {
            return res;
        }
        if (typeof res === 'string') {
            res = res ? JSON.parse(res) : res;
        }
        return res;
    },
    error => {
        console.error('响应错误:', error);
        const { response } = error;
        if (response) {
            switch (response.status) {
                case 400:
                    error.message = '请求参数错误';
                    break;
                case 401:
                    error.message = '未授权，请登录';
                    break;
                case 403:
                    error.message = '拒绝访问';
                    break;
                case 404:
                    error.message = '请求的资源不存在';
                    break;
                case 500:
                    error.message = '服务器错误';
                    break;
                default:
                    error.message = `未知错误: ${response.status}`;
            }
        } else {
            error.message = '网络连接失败';
        }
        return Promise.reject(error);
    }
);

export default http;
