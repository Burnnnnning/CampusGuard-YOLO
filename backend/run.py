"""
应用启动文件
"""
from app import create_app

app = create_app()

if __name__ == '__main__':
    print("=" * 50)
    print("YOLO校园监控异常行为检测系统")
    print("=" * 50)
    print("服务地址: http://localhost:5000")
    print("API文档: http://localhost:5000/api/info")
    print("=" * 50)

    app.run(host='0.0.0.0', port=5000, threaded=True, debug=False)
