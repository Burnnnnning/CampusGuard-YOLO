from datetime import timedelta
from flask.json.provider import DefaultJSONProvider

# 自定义 JSON 编码器，支持 timedelta 类型的序列化
# 用于处理 timedelta 类型的字段，将其转换为字符串表示
class CustomJSONProvider(DefaultJSONProvider):
    def default(self, obj):
        if isinstance(obj, timedelta):
            return str(obj)
        return super().default(obj)
