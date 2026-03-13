"""
数据库模块 - 负责异常事件的归档存储
"""
import sqlite3
from datetime import datetime
from typing import List, Optional
from app.config import DATABASE_PATH


class Database:
    """数据库操作类"""

    def __init__(self):
        """初始化数据库连接"""
        self._init_tables()

    def _get_connection(self):
        """获取数据库连接"""
        return sqlite3.connect(DATABASE_PATH)

    def _init_tables(self):
        """初始化数据表"""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                camera_id INTEGER NOT NULL,
                anomaly_type TEXT NOT NULL,
                confidence REAL,
                location TEXT,
                screenshot_path TEXT,
                video_clip_path TEXT,
                created_at TEXT NOT NULL,
                handled INTEGER DEFAULT 0
            )
        ''')

        conn.commit()
        conn.close()
        print("[数据库] 表初始化完成")

    def save_event(self, camera_id: int, anomaly_type: str, confidence: float,
                   location: str = None, screenshot_path: str = None) -> int:
        """
        保存异常事件

        Args:
            camera_id: 摄像头ID
            anomaly_type: 异常类型
            confidence: 置信度
            location: 位置
            screenshot_path: 截图路径

        Returns:
            事件ID
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO events (camera_id, anomaly_type, confidence, location, screenshot_path, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (camera_id, anomaly_type, confidence, location, screenshot_path, datetime.now().isoformat()))

        event_id = cursor.lastrowid
        conn.commit()
        conn.close()

        return event_id

    def query_events(self, camera_id: int = None, anomaly_type: str = None,
                     start_time: str = None, end_time: str = None,
                     limit: int = 100) -> List[dict]:
        """
        查询异常事件

        Args:
            camera_id: 摄像头ID（可选）
            anomaly_type: 异常类型（可选）
            start_time: 开始时间（可选）
            end_time: 结束时间（可选）
            limit: 返回数量限制

        Returns:
            事件列表
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        sql = 'SELECT * FROM events WHERE 1=1'
        params = []

        if camera_id is not None:
            sql += ' AND camera_id = ?'
            params.append(camera_id)

        if anomaly_type:
            sql += ' AND anomaly_type = ?'
            params.append(anomaly_type)

        if start_time:
            sql += ' AND created_at >= ?'
            params.append(start_time)

        if end_time:
            sql += ' AND created_at <= ?'
            params.append(end_time)

        sql += ' ORDER BY created_at DESC LIMIT ?'
        params.append(limit)

        cursor.execute(sql, params)
        rows = cursor.fetchall()
        conn.close()

        return self._rows_to_dicts(rows)

    def get_event(self, event_id: int) -> Optional[dict]:
        """获取单个事件"""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM events WHERE id = ?', (event_id,))
        row = cursor.fetchone()
        conn.close()

        if row:
            return self._row_to_dict(row)
        return None

    def _row_to_dict(self, row) -> dict:
        """将单行数据转换为字典"""
        return {
            'id': row[0],
            'camera_id': row[1],
            'anomaly_type': row[2],
            'confidence': row[3],
            'location': row[4],
            'screenshot_path': row[5],
            'video_clip_path': row[6],
            'created_at': row[7],
            'handled': bool(row[8])
        }

    def _rows_to_dicts(self, rows) -> List[dict]:
        """将多行数据转换为字典列表"""
        return [self._row_to_dict(row) for row in rows]


# 全局数据库实例
_db = None


def get_database() -> Database:
    """获取数据库实例（单例）"""
    global _db
    if _db is None:
        _db = Database()
    return _db
