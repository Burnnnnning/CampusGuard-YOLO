def make_response_data(data=None, message='成功', code=200):
    response = {
        'code': code,
        'message': message,
        'data': data
    }
    return response


def make_response_error(message='错误', code=500):
    response = {
        'code': code,
        'message': message,
        'data': None
    }
    return response

