"""
响应工具 - 统一 API 响应格式
"""
from typing import Any, Optional


def make_response_data(code: int = 200, message: str = 'success', data: Any = None) -> dict:
    """
    生成统一的 API 响应格式

    Args:
        code: 状态码
        message: 响应消息
        data: 响应数据

    Returns:
        标准化的响应字典
    """
    response = {
        'code': code,
        'message': message
    }

    if data is not None:
        response['data'] = data

    return response


def make_response_error(code: int = 500, message: str = 'error', error: Optional[str] = None) -> dict:
    """
    生成错误响应

    Args:
        code: 错误码
        message: 错误消息
        error: 详细错误信息

    Returns:
        标准化的错误响应字典
    """
    response = {
        'code': code,
        'message': message
    }

    if error:
        response['error'] = error

    return response
