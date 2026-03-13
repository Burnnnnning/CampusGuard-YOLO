"""
系统配置
"""
import os

# 模型配置
MODEL_PATH = os.path.join(os.path.dirname(__file__), '..', 'models', 'best.pt')
CONFIDENCE_THRESHOLD = 0.5

# 异常行为定义（基于需求文档）
ANOMALY_CLASSES = {
    'fall': '摔倒',
    'crowd': '人群聚集'
}

# 视频流配置
RTSP_TIMEOUT = 10
MAX_STREAMS = 3

# 数据库配置
DATABASE_PATH = os.path.join(os.path.dirname(__file__), '..', 'detection.db')

# 存储配置
SCREENSHOT_DIR = os.path.join(os.path.dirname(__file__), '..', 'screenshots')
LOG_DIR = os.path.join(os.path.dirname(__file__), '..', 'logs')

# 确保目录存在
os.makedirs(SCREENSHOT_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)
