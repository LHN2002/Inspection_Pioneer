"""
检测历史数据库模块
使用SQLite保存检测记录
"""
import sqlite3
import os
from datetime import datetime
from typing import Optional
from utils.logger_handler import logger

# 数据库文件路径
DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "detection_history.db")
# 历史图片存储目录
HISTORY_IMAGES_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "history_images")


def get_db_connection():
    """获取数据库连接"""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """初始化数据库表"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS detection_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            image_path TEXT NOT NULL,
            original_filename TEXT,
            result TEXT,
            mode TEXT,
            detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()
    logger.info("[db_handler] 数据库初始化完成")


def save_detection_record(image_path: str, original_filename: str, result: str, mode: str) -> int:
    """
    保存检测记录

    参数:
        image_path: 图片的绝对路径
        original_filename: 原始文件名
        result: 检测结果
        mode: 检测模式

    返回:
        记录ID
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO detection_history (image_path, original_filename, result, mode)
        VALUES (?, ?, ?, ?)
    ''', (image_path, original_filename, result, mode))
    record_id = cursor.lastrowid
    conn.commit()
    conn.close()
    logger.info(f"[db_handler] 保存检测记录 ID={record_id}, 结果={result}")
    return record_id


def get_detection_history(limit: int = 100, offset: int = 0) -> list[dict]:
    """
    获取检测历史记录

    参数:
        limit: 返回记录数
        offset: 偏移量

    返回:
        记录列表
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, image_path, original_filename, result, mode, detected_at
        FROM detection_history
        ORDER BY detected_at DESC
        LIMIT ? OFFSET ?
    ''', (limit, offset))
    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows]


def get_detection_by_id(record_id: int) -> Optional[dict]:
    """根据ID获取单条记录"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, image_path, original_filename, result, mode, detected_at
        FROM detection_history
        WHERE id = ?
    ''', (record_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def get_detection_stats() -> dict:
    """获取检测统计信息"""
    conn = get_db_connection()
    cursor = conn.cursor()

    # 总记录数
    cursor.execute('SELECT COUNT(*) as total FROM detection_history')
    total = cursor.fetchone()['total']

    # 正常/异常统计
    cursor.execute('''
        SELECT
            SUM(CASE WHEN result = '正常' THEN 1 ELSE 0 END) as normal_count,
            SUM(CASE WHEN result != '正常' THEN 1 ELSE 0 END) as anomaly_count
        FROM detection_history
    ''')
    stats = cursor.fetchone()

    # 各类异常统计
    cursor.execute('''
        SELECT result, COUNT(*) as count
        FROM detection_history
        WHERE result != '正常'
        GROUP BY result
        ORDER BY count DESC
        LIMIT 10
    ''')
    anomaly_types = [dict(row) for row in cursor.fetchall()]

    conn.close()

    return {
        "total": total,
        "normal_count": stats['normal_count'] or 0,
        "anomaly_count": stats['anomaly_count'] or 0,
        "anomaly_types": anomaly_types
    }


def delete_detection_record(record_id: int) -> bool:
    """删除指定记录"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM detection_history WHERE id = ?', (record_id,))
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    if deleted:
        logger.info(f"[db_handler] 删除记录 ID={record_id}")
    return deleted


# 初始化数据库
init_db()
