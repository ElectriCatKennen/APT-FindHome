# Copyright (c) 2026 ElectriCat
# SPDX-License-Identifier: MIT

"""数据库管理器 —— 基于 SQLite 的事务安全数据存储。

提供 DatabaseManager 类，封装 SQLite 数据库的创建、写入、查询操作。
使用 WAL 模式 + 事务原子性，确保意外中断时数据不会损坏。
"""

from __future__ import annotations

import sqlite3
import threading
from typing import Any, Dict, List, Optional


class DatabaseManager:
    """SQLite 数据库管理器，支持事务安全写入。

    自动启用 WAL 模式，写入操作使用事务包装，意外中断时可安全恢复。

    Attributes:
        db_path: 数据库文件路径。
    """

    def __init__(self, db_path: str) -> None:
        """初始化 DatabaseManager。

        Args:
            db_path: 数据库文件路径（如 "data/beike.db"）。
        """
        self.db_path = db_path
        self._conn: Optional[sqlite3.Connection] = None
        self._lock = threading.Lock()

    # ------------------------------------------------------------------
    # 连接管理
    # ------------------------------------------------------------------

    def _get_conn(self) -> sqlite3.Connection:
        """获取数据库连接，按需创建。

        Returns:
            SQLite 连接对象。
        """
        if self._conn is None:
            self._conn = sqlite3.connect(self.db_path)
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA synchronous=NORMAL")
        return self._conn

    def close(self) -> None:
        """关闭数据库连接。"""
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def __enter__(self) -> "DatabaseManager":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    # ------------------------------------------------------------------
    # 表管理
    # ------------------------------------------------------------------

    def create_table(self, table_name: str, columns: Dict[str, str]) -> None:
        """创建表（如果不存在）。

        Args:
            table_name: 表名。
            columns:    列定义字典，键为列名，值为 SQL 类型。
                        如 {"name": "TEXT", "price": "INTEGER", "url": "TEXT UNIQUE"}。
        """
        col_defs = ", ".join(f"{k} {v}" for k, v in columns.items())
        sql = f"CREATE TABLE IF NOT EXISTS {table_name} ({col_defs})"
        with self._lock:
            self._get_conn().execute(sql)
            self._get_conn().commit()

    def drop_table(self, table_name: str) -> None:
        """删除表。

        Args:
            table_name: 表名。
        """
        with self._lock:
            self._get_conn().execute(f"DROP TABLE IF EXISTS {table_name}")
            self._get_conn().commit()

    # ------------------------------------------------------------------
    # 数据写入
    # ------------------------------------------------------------------

    def append(self, table_name: str, data: Dict[str, Any]) -> None:
        """插入单条记录。

        Args:
            table_name: 表名。
            data:       数据字典，键为列名。
        """
        cols = ", ".join(data.keys())
        placeholders = ", ".join("?" for _ in data)
        sql = f"INSERT INTO {table_name} ({cols}) VALUES ({placeholders})"
        with self._lock:
            self._get_conn().execute(sql, list(data.values()))
            self._get_conn().commit()

    def append_batch(self, table_name: str, data_list: List[Dict[str, Any]]) -> None:
        """批量插入多条记录。

        Args:
            table_name: 表名。
            data_list:  数据字典列表。
        """
        if not data_list:
            return
        cols = ", ".join(data_list[0].keys())
        placeholders = ", ".join("?" for _ in data_list[0])
        sql = f"INSERT INTO {table_name} ({cols}) VALUES ({placeholders})"
        with self._lock:
            self._get_conn().executemany(
                sql, [list(d.values()) for d in data_list]
            )
            self._get_conn().commit()

    # ------------------------------------------------------------------
    # 数据查询
    # ------------------------------------------------------------------

    def load_all(self, table_name: str) -> List[Dict[str, Any]]:
        """查询指定表的所有记录。

        Args:
            table_name: 表名。

        Returns:
            记录字典列表。
        """
        cursor = self._get_conn().execute(f"SELECT * FROM {table_name}")
        columns = [d[0] for d in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def query(
        self,
        table_name: str,
        where: Optional[str] = None,
        params: Optional[tuple] = None,
    ) -> List[Dict[str, Any]]:
        """条件查询。

        Args:
            table_name: 表名。
            where:      WHERE 子句（不含 "WHERE" 关键字），如 "street = ?"。
            params:     参数元组。

        Returns:
            记录字典列表。
        """
        sql = f"SELECT * FROM {table_name}"
        if where:
            sql += f" WHERE {where}"
        cursor = self._get_conn().execute(sql, params or ())
        columns = [d[0] for d in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def count(self, table_name: str) -> int:
        """统计指定表的记录数。

        Args:
            table_name: 表名。

        Returns:
            记录总数。
        """
        cursor = self._get_conn().execute(f"SELECT COUNT(*) FROM {table_name}")
        row = cursor.fetchone()
        return row[0] if row else 0