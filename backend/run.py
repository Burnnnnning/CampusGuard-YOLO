# -*- coding: utf-8 -*-
from app import create_app
from app.config import Config

app = create_app()

if __name__ == '__main__':
    print("=" * 60)
    print("YOLO校园监控异常行为检测系统")
    print(f"服务地址: http://0.0.0.0:5000")
    print(f"计算设备: {Config.DEVICE} {'[GPU]' if Config.USE_GPU else '[CPU]'}")
    print(f"置信度阈值: {Config.CONFIDENCE_THRESHOLD}")
    print(f"API模块: stream / events / cameras / system")
    print(f"数据库: {Config.MYSQL_HOST}:{Config.MYSQL_PORT}/{Config.MYSQL_DATABASE}")
    print("=" * 60)

    app.run(debug=Config.DEBUG, host='0.0.0.0', port=5000, threaded=True)
