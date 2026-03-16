"""
响应工具 - 统一 API 响应格式
"""

def make_response_data(data=None, message='成功', code=200):
    """
    生成统一的 API 响应格式

    Args:
        data: 响应数据
        message: 响应消息
        code: 状态码

    Returns:
        标准化的响应字典
    """
    response = {
        'code': code,
        'message': message,
        'data': data
    }
    return response


def make_response_error(code=500, message='错误', error=None):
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
