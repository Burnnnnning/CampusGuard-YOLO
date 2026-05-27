import axios from 'axios';

// 创建axios实例，设置基础URL和超时时间
// 并添加请求拦截器和响应拦截器
// 在API层不需要写重复的前缀，因为baseURL已经包含了/api
const http = axios.create({
    baseURL: '/api',
    timeout: 60000
});

// 请求拦截器
// 自动添加Content-Type头
// 如果是POST请求，且数据是FormData类型，添加multipart/form-data头
// 如果是其他请求，添加application/json;charset=utf-8头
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

// 响应拦截器
// 自动解析JSON响应
// 如果响应类型是blob，直接返回
// 如果响应是字符串，尝试解析为JSON对象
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

// 导出axios实例，用于在其他文件中调用
// 在其他文件中直接用import http from '@/utils/http.js'即可使用
export default http;
