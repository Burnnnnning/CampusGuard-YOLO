"""
路由模块 - API 路由定义
"""

from .stream import stream_bp
from .events import events_bp
from .system import system_bp
from .camera import camera_bp

__all__ = ['stream_bp', 'events_bp', 'system_bp', 'camera_bp']
