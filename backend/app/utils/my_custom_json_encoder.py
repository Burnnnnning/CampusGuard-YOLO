"""
自定义 JSON 编码器 - 处理 SQLAlchemy 对象序列化
"""
import decimal
from datetime import datetime, date, timedelta
from flask.json.provider import DefaultJSONProvider


class CustomJSONProvider(DefaultJSONProvider):
    """
    自定义 JSON 提供器，用于处理 SQLAlchemy 对象和特殊类型
    Flask 2.3+ 使用此方式替代 JSONEncoder
    """

    def default(self, obj):
        """处理特殊类型的序列化"""

        # 处理 timedelta
        if isinstance(obj, timedelta):
            return str(obj)

        # 处理 SQLAlchemy 模型对象
        if hasattr(obj, 'to_dict'):
            return obj.to_dict()

        # 处理 datetime
        if isinstance(obj, datetime):
            return obj.isoformat()

        # 处理 date
        if isinstance(obj, date):
            return obj.isoformat()

        # 处理 decimal
        if isinstance(obj, decimal.Decimal):
            return float(obj)

        # 处理 bytes
        if isinstance(obj, bytes):
            return obj.decode('utf-8')

        # 处理集合
        if hasattr(obj, '__iter__') and not isinstance(obj, (str, bytes)):
            return list(obj)

        return super().default(obj)


# 保持向后兼容的别名
SQLAJSONEncoder = CustomJSONProvider
