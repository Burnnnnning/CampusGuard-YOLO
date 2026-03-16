"""
数据库工具 - 数据库初始化和会话管理
"""
from app.models import db, init_system_config


def init_database(app):
    """
    初始化数据库

    Args:
        app: Flask 应用实例
    """
    db.init_app(app)

    with app.app_context():
        db.create_all()
        init_system_config()
        print("[数据库] 数据库表初始化完成")
        print("[数据库] 系统配置初始化完成")


def get_db():
    """
    获取数据库会话（用于依赖注入）

    Returns:
        SQLAlchemy 会话
    """
    return db.session


class DatabaseSession:
    """数据库会话上下文管理器"""

    def __enter__(self):
        self.session = db.session
        return self.session

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is None:
            self.session.commit()
        else:
            self.session.rollback()
        self.session.close()
