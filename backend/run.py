"""
应用启动文件
"""
from app import create_app
from app.config import Config

# 创建应用实例
app = create_app()

if __name__ == '__main__':
    print("=" * 60)
    print("YOLO校园监控异常行为检测系统 v2.0")
    print("=" * 60)
    print(f"服务地址: http://0.0.0.0:5000")
    print(f"架构: 三层架构 (routes → services → models)")
    print(f"数据库: {Config.SQLALCHEMY_DATABASE_URI[:50]}...")
    print(f"最大流数量: {Config.MAX_STREAMS}")
    print(f"置信度阈值: {Config.CONFIDENCE_THRESHOLD}")
    print("=" * 60)
    print("API 端点:")
    print("  - GET  /                         系统信息")
    print("  - GET  /system/info              系统详情")
    print("  - GET  /system/health            健康检查")
    print("  - GET  /system/config            系统配置")
    print("")
    print("  视频检测 (支持 RTSP 流和本地视频文件):")
    print("  - POST /stream/start             启动视频检测")
    print("  - POST /stream/<id>/stop         停止视频流")
    print("  - GET  /stream/<id>/feed         视频流画面")
    print("  - GET  /stream/<id>/status       视频流状态")
    print("  - GET  /stream/status            所有流状态")
    print("  - GET  /stream/videos/list       列出可用视频文件")
    print("  - GET  /stream/videos/<id>/anomalies 获取视频异常")
    print("  - GET  /stream/model/classes     模型类别信息")
    print("")
    print("  事件管理:")
    print("  - GET  /events                   查询事件")
    print("  - GET  /events/<id>              事件详情")
    print("  - POST /events/<id>/handle       标记事件")
    print("  - DELETE /events/<id>            删除事件")
    print("  - GET  /events/statistics        事件统计")
    print("=" * 60)

    # 运行应用
    app.run(
        host='0.0.0.0',
        port=5000,
        threaded=True,
        debug=Config.DEBUG
    )
