# Copyright (c) 2026 ElectriCat
#
# Use of this software is governed by the Business Source License included
# in the LICENSE file.
#
# Change Date: 2030-08-06
#
# On the date above, in accordance with the Business Source License, use
# of this software will be governed by Apache License, Version 2.0.

"""APT 配置管理器。

基于 YAML 的配置管理模块，为 APT 工具提供统一的配置加载、合并与访问接口。
支持默认配置、YAML 文件配置、运行时覆盖三层优先级叠加。
"""

from __future__ import annotations

import os
from typing import Any, Optional

import yaml

# ──────────────────────────────────────────────────────────────────────
# 默认配置
# ──────────────────────────────────────────────────────────────────────

DEFAULT_CONFIG: dict[str, Any] = {
    # 路径配置
    "paths": {
        "root_dir": ".",
        "output_dir": None,
        "config_dir": None,
        "data_dir": None,
    },
    # 百度地图 API 配置
    "baidu_map": {
        "ak_env": "BAIDU_MAP_AK",
        "sk_env": "BAIDU_MAP_SK",
        "host": "https://api.map.baidu.com",
        "timeout": 30,
        "wait_time": 1.0,
    },
    # 浏览器配置（Selenium）
    "browser": {
        "chrome_binary_env": "CHROME_BINARY_LOCATION",
        "headless": False,
        "timeout": 10,
    },
    # 搜索配置
    "search": {
        "poi_types": [
            "房地产",
            "购物",
            "教育",
            "医疗",
            "交通设施",
            "生活服务",
            "餐饮",
            "金融",
            "文体休闲",
            "政府机构",
        ],
        "default_radius": 3000,
        "default_scope": 2,
    },
    # 导出配置
    "export": {
        "output_mode": "MV",
        "addname": "",
    },
    # 贝壳找房配置
    "beike": {
        "base_url": "https://hz.fang.ke.com/loupan/",
        "sale_status_limit": ["待售", "在售"],
        "house_type_limit": ["住宅"],
        "price_limit": [0, 40000],
        "street_limit": [],
    },
    # 房天下租房配置
    "fangtianxia": {
        "base_url": "https://hz.zu.fang.com/",
        "price_limit": [0, 4000],
        "square_limit": [40, 200],
        "rent_type_limit": ["整租", "合租主卧", "合租次卧"],
    },
}


# ──────────────────────────────────────────────────────────────────────
# 配置管理器
# ──────────────────────────────────────────────────────────────────────


class AptConfig:
    """APT 配置管理器。

    通过三层优先级叠加确定最终配置值（高优先级覆盖低优先级）：
      1. 默认配置（DEFAULT_CONFIG）
      2. YAML 文件配置（若提供且文件存在）
      3. 运行时覆盖（overrides）

    Parameters
    ----------
    config_path : str or None
        YAML 配置文件路径。为 None 时仅使用默认配置。
    overrides : dict or None
        运行时覆盖配置，键路径与 DEFAULT_CONFIG 一致。
    """

    def __init__(
        self, config_path: Optional[str] = None, overrides: Optional[dict] = None
    ) -> None:
        # 第 1 层：深拷贝默认配置
        self._config: dict[str, Any] = _deep_merge({}, DEFAULT_CONFIG)

        # 第 2 层：加载 YAML 文件配置
        if config_path is not None:
            file_cfg = self._load_yaml(config_path)
            if file_cfg:
                self._config = _deep_merge(self._config, file_cfg)

        # 第 3 层：应用运行时覆盖
        if overrides is not None:
            self._config = _deep_merge(self._config, overrides)

    # ── 私有方法 ──────────────────────────────────────────────────────

    @staticmethod
    def _load_yaml(config_path: str) -> dict[str, Any]:
        """加载 YAML 配置文件，文件不存在时返回空字典。

        Parameters
        ----------
        config_path : str
            YAML 文件路径。

        Returns
        -------
        dict[str, Any]
            解析后的配置字典，文件不存在时返回空字典。
        """
        if not os.path.isfile(config_path):
            return {}
        with open(config_path, "r", encoding="utf-8") as f:
            data: dict[str, Any] = yaml.safe_load(f) or {}
        return data

    # ── 公共方法 ──────────────────────────────────────────────────────

    def effective_output_dir(self, root_dir: str) -> str:
        """获取有效输出目录。

        若配置中显式设置了 output_dir 则返回该值，
        否则返回 root_dir。

        Parameters
        ----------
        root_dir : str
            根目录路径。

        Returns
        -------
        str
            输出目录路径。
        """
        output_dir = self._config.get("paths", {}).get("output_dir")
        return str(output_dir) if output_dir else root_dir

    def to_dict(self) -> dict[str, Any]:
        """将当前配置序列化为字典。

        Returns
        -------
        dict[str, Any]
            配置字典。
        """
        return _deep_merge({}, self._config)

    # ── 属性访问器 ─────────────────────────────────────────────────────

    @property
    def paths(self) -> dict[str, Any]:
        """路径配置。"""
        return dict(self._config.get("paths", {}))

    @property
    def baidu_map(self) -> dict[str, Any]:
        """百度地图 API 配置。"""
        return dict(self._config.get("baidu_map", {}))

    @property
    def browser(self) -> dict[str, Any]:
        """浏览器（Selenium）配置。"""
        return dict(self._config.get("browser", {}))

    @property
    def search(self) -> dict[str, Any]:
        """搜索配置。"""
        return dict(self._config.get("search", {}))

    @property
    def export(self) -> dict[str, Any]:
        """导出配置。"""
        return dict(self._config.get("export", {}))

    @property
    def beike(self) -> dict[str, Any]:
        """贝壳找房配置。"""
        return dict(self._config.get("beike", {}))

    @property
    def fangtianxia(self) -> dict[str, Any]:
        """房天下租房配置。"""
        return dict(self._config.get("fangtianxia", {}))


# ──────────────────────────────────────────────────────────────────────
# 工具函数
# ──────────────────────────────────────────────────────────────────────


def _deep_merge(base: dict[str, Any], overlay: dict[str, Any]) -> dict[str, Any]:
    """递归合并两个字典，overlay 中的值覆盖 base 中的值。

    Parameters
    ----------
    base : dict
        基准字典（会被原地修改）。
    overlay : dict
        覆盖字典。

    Returns
    -------
    dict
        合并后的字典。
    """
    for key, value in overlay.items():
        if key in base and isinstance(base[key], dict) and isinstance(value, dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value
    return base


def load_config(
    config_path: str, overrides: Optional[dict] = None
) -> AptConfig:
    """加载 APT 配置的便捷函数。

    Parameters
    ----------
    config_path : str
        YAML 配置文件路径。
    overrides : dict or None
        运行时覆盖配置。

    Returns
    -------
    AptConfig
        配置管理器实例。
    """
    return AptConfig(config_path=config_path, overrides=overrides)