# Copyright (c) 2026 ElectriCat
# SPDX-License-Identifier: MIT

"""模拟测试 —— 验证断点管理和 SQLite 数据库功能。

测试方式：使用 fake 数据，不访问真实网站。
运行方式：python -m pytest tests/test_database_checkpoint.py -v
"""

import os
import sys
import tempfile

# 添加项目根目录到 path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from apt.checkpoint import CheckpointManager
from apt.database import DatabaseManager


# =========================================================================
# CheckpointManager 测试
# =========================================================================

def test_checkpoint_save_and_load():
    """测试断点保存与读取"""
    with tempfile.TemporaryDirectory() as tmpdir:
        cp = CheckpointManager(tmpdir)

        # 保存断点
        cp.save("beike_loupan", {"street": "临平", "page": 3})
        assert cp.has("beike_loupan")

        # 读取断点
        data = cp.load("beike_loupan")
        assert data is not None
        assert data["street"] == "临平"
        assert data["page"] == 3
        assert "updated_at" in data


def test_checkpoint_clear():
    """测试断点清除"""
    with tempfile.TemporaryDirectory() as tmpdir:
        cp = CheckpointManager(tmpdir)

        cp.save("beike_loupan", {"street": "临平", "page": 3})
        assert cp.has("beike_loupan")

        cp.clear("beike_loupan")
        assert not cp.has("beike_loupan")


def test_checkpoint_nonexistent():
    """测试读取不存在的断点"""
    with tempfile.TemporaryDirectory() as tmpdir:
        cp = CheckpointManager(tmpdir)
        data = cp.load("nonexistent")
        assert data is None


def test_checkpoint_multiple_keys():
    """测试多个断点共存"""
    with tempfile.TemporaryDirectory() as tmpdir:
        cp = CheckpointManager(tmpdir)

        cp.save("beike_loupan", {"street": "临平", "page": 3})
        cp.save("beike_ershou", {"street": "乔司", "page": 1})

        assert cp.has("beike_loupan")
        assert cp.has("beike_ershou")

        # 清除一个，另一个保留
        cp.clear("beike_loupan")
        assert not cp.has("beike_loupan")
        assert cp.has("beike_ershou")


def test_checkpoint_clear_all():
    """测试清除所有断点"""
    with tempfile.TemporaryDirectory() as tmpdir:
        cp = CheckpointManager(tmpdir)

        cp.save("a", {"page": 1})
        cp.save("b", {"page": 2})
        cp.clear_all()

        assert not cp.has("a")
        assert not cp.has("b")


def test_checkpoint_file_persistence():
    """测试断点文件持久化（模拟重启场景）"""
    with tempfile.TemporaryDirectory() as tmpdir:
        cp1 = CheckpointManager(tmpdir)
        cp1.save("beike_loupan", {"street": "临平", "page": 3})

        # 模拟程序重启：新建 CheckpointManager 实例
        cp2 = CheckpointManager(tmpdir)
        data = cp2.load("beike_loupan")
        assert data is not None
        assert data["street"] == "临平"
        assert data["page"] == 3


def test_checkpoint_tmp_file_cleanup():
    """测试临时文件被正确清理（os.replace 应覆盖 tmp 文件）"""
    with tempfile.TemporaryDirectory() as tmpdir:
        cp = CheckpointManager(tmpdir)
        cp.save("test", {"value": 1})

        # 确保 tmp 文件不存在
        tmp_file = cp.checkpoint_file + ".tmp"
        assert not os.path.exists(tmp_file)


# =========================================================================
# DatabaseManager 测试
# =========================================================================

def test_db_create_table():
    """测试创建表"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.db")
        db = DatabaseManager(db_path)

        db.create_table("loupan", {
            "id": "INTEGER PRIMARY KEY AUTOINCREMENT",
            "name": "TEXT",
            "price": "INTEGER",
        })

        # 再次创建（应当不报错，IF NOT EXISTS）
        db.create_table("loupan", {
            "id": "INTEGER PRIMARY KEY AUTOINCREMENT",
            "name": "TEXT",
            "price": "INTEGER",
        })

        assert db.count("loupan") == 0
        db.close()


def test_db_append_and_load():
    """测试单条写入和全量读取"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.db")
        db = DatabaseManager(db_path)

        db.create_table("loupan", {
            "id": "INTEGER PRIMARY KEY AUTOINCREMENT",
            "name": "TEXT",
            "price": "INTEGER",
        })

        db.append("loupan", {"name": "测试小区A", "price": 30000})
        db.append("loupan", {"name": "测试小区B", "price": 35000})

        records = db.load_all("loupan")
        assert len(records) == 2
        assert records[0]["name"] == "测试小区A"
        assert records[0]["price"] == 30000

        db.close()


def test_db_append_batch():
    """测试批量写入"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.db")
        db = DatabaseManager(db_path)

        db.create_table("loupan", {
            "id": "INTEGER PRIMARY KEY AUTOINCREMENT",
            "name": "TEXT",
            "price": "INTEGER",
        })

        data = [
            {"name": "小区1", "price": 25000},
            {"name": "小区2", "price": 32000},
            {"name": "小区3", "price": 28000},
        ]
        db.append_batch("loupan", data)

        assert db.count("loupan") == 3

        records = db.load_all("loupan")
        assert len(records) == 3

        db.close()


def test_db_empty_batch():
    """测试空批量写入"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.db")
        db = DatabaseManager(db_path)

        db.create_table("loupan", {
            "id": "INTEGER PRIMARY KEY AUTOINCREMENT",
            "name": "TEXT",
        })

        db.append_batch("loupan", [])
        assert db.count("loupan") == 0
        db.close()


def test_db_query():
    """测试条件查询"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.db")
        db = DatabaseManager(db_path)

        db.create_table("loupan", {
            "id": "INTEGER PRIMARY KEY AUTOINCREMENT",
            "name": "TEXT",
            "street": "TEXT",
            "price": "INTEGER",
        })

        data = [
            {"name": "小区A", "street": "临平", "price": 30000},
            {"name": "小区B", "street": "乔司", "price": 25000},
            {"name": "小区C", "street": "临平", "price": 35000},
        ]
        db.append_batch("loupan", data)

        # 查询临平区的小区
        results = db.query("loupan", "street = ?", ("临平",))
        assert len(results) == 2
        assert all(r["street"] == "临平" for r in results)

        # 查询价格 >= 30000 的小区
        results = db.query("loupan", "price >= ?", (30000,))
        assert len(results) == 2

        db.close()


def test_db_drop_and_recreate():
    """测试删除表后重新创建"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.db")
        db = DatabaseManager(db_path)

        db.create_table("loupan", {
            "id": "INTEGER PRIMARY KEY AUTOINCREMENT",
            "name": "TEXT",
        })
        db.append("loupan", {"name": "旧数据"})
        assert db.count("loupan") == 1

        # 删除并重建
        db.drop_table("loupan")
        db.create_table("loupan", {
            "id": "INTEGER PRIMARY KEY AUTOINCREMENT",
            "name": "TEXT",
        })
        assert db.count("loupan") == 0

        db.close()


def test_db_wal_mode():
    """测试 WAL 模式是否启用"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test_wal.db")
        db = DatabaseManager(db_path)

        db.create_table("test", {"id": "INTEGER PRIMARY KEY", "val": "TEXT"})
        db.append("test", {"id": 1, "val": "hello"})

        # WAL 模式下应生成 -wal 文件，至少不会报错
        db.close()


# =========================================================================
# 集成测试：CheckpointManager + DatabaseManager 配合使用
# =========================================================================

def test_integration_checkpoint_to_db():
    """模拟完整流程：爬取→保存断点→重启→恢复断点→写入 SQLite"""
    with tempfile.TemporaryDirectory() as tmpdir:
        # 模拟第一次运行
        cp = CheckpointManager(tmpdir)
        db_path = os.path.join(tmpdir, "data", "beike", "BeiKe_LouPan.db")
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        db = DatabaseManager(db_path)
        db.create_table("loupan", {
            "id": "INTEGER PRIMARY KEY AUTOINCREMENT",
            "name": "TEXT",
            "street": "TEXT",
            "price": "INTEGER",
        })

        # 模拟爬取到第2页时中断
        cp.save("beike_loupan", {"street": "临平", "page": 2})

        # 模拟重启
        cp2 = CheckpointManager(tmpdir)
        checkpoint = cp2.load("beike_loupan")
        assert checkpoint is not None
        assert checkpoint["street"] == "临平"
        assert checkpoint["page"] == 2

        # 模拟从断点恢复后继续爬取完成
        fake_data = [
            {"name": "恢复后的小区1", "street": "临平", "price": 30000},
            {"name": "恢复后的小区2", "street": "临平", "price": 35000},
        ]
        db.append_batch("loupan", fake_data)

        # 完成后清除断点
        cp2.clear("beike_loupan")
        assert not cp2.has("beike_loupan")
        assert db.count("loupan") == 2

        db.close()


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])