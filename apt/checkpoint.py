# Copyright (c) 2026 ElectriCat
# SPDX-License-Identifier: MIT

"""断点管理器 —— 持久化爬取进度，支持不限日期恢复。

CheckpointManager 将爬取进度写入 <data>/checkpoint.json，
每次启动时读取，完成后自动清除。不依赖日期，因此可以跨天恢复。
"""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime
from typing import Any, Dict, Optional


class CheckpointManager:
    """持久化断点管理器，支持不限日期恢复。

    将爬取进度记录在 checkpoint 文件中，粒度到街道+页码。
    重启时自动读取，从上次中断位置继续爬取。

    Attributes:
        checkpoint_file: checkpoint 文件路径。
    """

    def __init__(self, root_dir: str, filename: str = "checkpoint.json") -> None:
        """初始化 CheckpointManager。

        Args:
            root_dir: 项目根目录，checkpoint 文件保存在 <root_dir>/data/ 下。
            filename: checkpoint 文件名，默认 "checkpoint.json"。
        """
        self.checkpoint_file = os.path.join(root_dir, "data", filename)
        os.makedirs(os.path.dirname(self.checkpoint_file), exist_ok=True)
        self._lock = threading.Lock()

    # ------------------------------------------------------------------
    # 公共接口
    # ------------------------------------------------------------------

    def save(self, key: str, data: Dict[str, Any]) -> None:
        """保存指定 key 的断点信息。

        Args:
            key:  断点标识（如 "beike_loupan"）。
            data: 断点数据（如 {"street": "临平", "page": 3}）。
        """
        with self._lock:
            checkpoints = self._load_all()
            checkpoints[key] = {**data, "updated_at": datetime.now().isoformat()}
            self._write_all(checkpoints)

    def load(self, key: str) -> Optional[Dict[str, Any]]:
        """读取指定 key 的断点信息。

        Args:
            key: 断点标识。

        Returns:
            断点数据字典，不存在时返回 None。
        """
        checkpoints = self._load_all()
        return checkpoints.get(key)

    def clear(self, key: str) -> None:
        """清除指定 key 的断点。

        Args:
            key: 断点标识。
        """
        with self._lock:
            checkpoints = self._load_all()
            checkpoints.pop(key, None)
            self._write_all(checkpoints)

    def has(self, key: str) -> bool:
        """检查指定 key 的断点是否存在。

        Args:
            key: 断点标识。

        Returns:
            存在返回 True，否则 False。
        """
        checkpoints = self._load_all()
        return key in checkpoints

    def clear_all(self) -> None:
        """清除所有断点。"""
        with self._lock:
            self._write_all({})

    # ------------------------------------------------------------------
    # 内部方法
    # ------------------------------------------------------------------

    def _load_all(self) -> Dict[str, Any]:
        """读取完整的 checkpoint 字典。"""
        if not os.path.exists(self.checkpoint_file):
            return {}
        try:
            with open(self.checkpoint_file, "r", encoding="utf-8") as f:
                data: Dict[str, Any] = json.load(f)
                return data
        except (json.JSONDecodeError, OSError):
            return {}

    def _write_all(self, checkpoints: Dict[str, Any]) -> None:
        """写入完整的 checkpoint 字典。"""
        tmp_file = self.checkpoint_file + ".tmp"
        with open(tmp_file, "w", encoding="utf-8") as f:
            json.dump(checkpoints, f, ensure_ascii=False, indent=2)
        os.replace(tmp_file, self.checkpoint_file)