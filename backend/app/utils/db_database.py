from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine, NullPool
from app.config import DATABASE_URI

# 数据库连接池, 用于管理数据库连接, 避免频繁创建和销毁连接
# 每个连接池实例对应一个数据库连接, 连接池可以管理多个数据库连接
class MyDatabase:
    _engine = None
    _Session = None

    @classmethod
    def initialize(cls):
        if cls._engine is None:
            cls._engine = create_engine(DATABASE_URI, pool_pre_ping=True, pool_recycle=3600, poolclass=NullPool)
            cls._Session = sessionmaker(bind=cls._engine)

    # 获取数据库会话, 用于执行数据库操作
    # 每个会话对应一个数据库连接, 会话可以执行多个数据库操作
    @classmethod
    def get_session(cls):
        if cls._Session is None:
            cls.initialize()
        return cls._Session()
