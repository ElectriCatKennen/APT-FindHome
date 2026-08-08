# Copyright (c) 2026 ElectriCat
#
# Use of this software is governed by the Business Source License included
# in the LICENSE file.
#
# Change Date: 2030-08-06
#
# On the date above, in accordance with the Business Source License, use
# of this software will be governed by Apache License, Version 2.0.

"""APT 基础配置模块。

提供 FilePathConfig 类，统一管理文件路径、JSON 数据库、Excel 读写等基础操作。
本模块中的 config 导入为可选依赖，当上层配置模块不可用时自动降级为环境变量方案。
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, Optional

import pandas as pd
from bs4 import BeautifulSoup
from dotenv import dotenv_values
from PIL import Image

# ---------------------------------------------------------------------------
# 可选导入：..config 模块，失败时降级为环境变量 + 默认值
# ---------------------------------------------------------------------------
try:
    from ..config import config as _app_config

    _HAS_CONFIG = True
except (ImportError, AttributeError):
    _HAS_CONFIG = False

logger = logging.getLogger(__name__)


class FilePathConfig:
    """文件路径与基础 IO 配置类。

    统一管理项目文件路径、JSON 数据库、Excel/HTML/WebP 文件的读写操作。
    根据构造参数按需创建 config/、json/、html/、webp/、excel/ 等子目录。

    Attributes:
        root_dir:        项目根目录（Path 对象）
        config_dir:      配置目录
        json_dir:        JSON 数据目录
        html_dir:        HTML 文件目录
        webp_dir:        WebP 图片目录
        excel_dir:       Excel 文件目录
        database_path:   数据库 JSON 文件路径（由 database_name 指定）
        log_level:       日志级别名称
    """

    def __init__(
        self,
        root_dir: str | Path,
        log_level: str = "INFO",
        has_env: bool = True,
        has_config_dir: bool = True,
        database_name: Optional[str] = None,
        has_json_dir: bool = True,
        has_html_dir: bool = True,
        has_webp_dir: bool = True,
        has_excel_dir: bool = True,
    ) -> None:
        """初始化 FilePathConfig。

        Args:
            root_dir:        项目根目录路径。
            log_level:       日志级别，默认 "INFO"。
            has_env:         是否加载 .env 文件。
            has_config_dir:  是否创建 config/ 子目录。
            database_name:   数据库文件名（如 "database.json"），为 None 则不创建数据库文件。
            has_json_dir:    是否创建 json/ 子目录。
            has_html_dir:    是否创建 html/ 子目录。
            has_webp_dir:    是否创建 webp/ 子目录。
            has_excel_dir:   是否创建 excel/ 子目录。
        """
        self.root_dir = Path(root_dir).resolve()
        self.log_level = log_level.upper()

        # 配置日志
        logging.basicConfig(level=getattr(logging, self.log_level, logging.INFO))

        # 按需创建子目录
        self.config_dir = self._CreateDirPath(self.root_dir / "config") if has_config_dir else self.root_dir
        self.json_dir = self._CreateDirPath(self.root_dir / "json") if has_json_dir else self.root_dir
        self.html_dir = self._CreateDirPath(self.root_dir / "html") if has_html_dir else self.root_dir
        self.webp_dir = self._CreateDirPath(self.root_dir / "webp") if has_webp_dir else self.root_dir
        self.excel_dir = self._CreateDirPath(self.root_dir / "excel") if has_excel_dir else self.root_dir

        # 数据库文件路径
        self.database_path: Optional[Path] = None
        if database_name:
            self.database_path = self.json_dir / database_name

        # 加载 .env 文件
        self._env: Dict[str, str] = {}
        if has_env:
            self._env = self.ReadDotEnv()

        # 从可选配置模块读取缺省值
        self._config: Optional[Dict[str, Any]] = None
        if _HAS_CONFIG and _app_config is not None:
            self._config = _app_config if isinstance(_app_config, dict) else {}

    # ------------------------------------------------------------------
    # 环境变量
    # ------------------------------------------------------------------

    def ReadDotEnv(self, dotenv_path: Optional[str | Path] = None) -> Dict[str, str]:
        """读取 .env 文件并返回键值对字典。

        Args:
            dotenv_path: .env 文件路径，为 None 时自动在 root_dir 下查找。

        Returns:
            环境变量键值对字典。
        """
        if dotenv_path is None:
            dotenv_path = self.root_dir / ".env"
        else:
            dotenv_path = Path(dotenv_path)

        if dotenv_path.exists():
            logger.info("正在加载环境变量文件: %s", dotenv_path)
            return dict(dotenv_values(str(dotenv_path)))
        logger.warning("环境变量文件不存在: %s", dotenv_path)
        return {}

    def _get_env(self, key: str, default: Any = None) -> Any:
        """从 .env 中获取配置值，优先从 config 模块获取。

        Args:
            key:     配置键名。
            default: 默认值。

        Returns:
            配置值。
        """
        if self._config and key in self._config:
            return self._config[key]
        return self._env.get(key, default)

    # ------------------------------------------------------------------
    # JSON 操作
    # ------------------------------------------------------------------

    def ReadJSON(self, filepath: str | Path) -> Dict[str, Any]:
        """读取 JSON 文件并返回字典。

        Args:
            filepath: JSON 文件路径。

        Returns:
            解析后的字典。文件不存在时返回空字典。
        """
        filepath = Path(filepath)
        if not filepath.exists():
            logger.warning("JSON 文件不存在: %s", filepath)
            return {}
        try:
            with filepath.open("r", encoding="utf-8") as f:
                data: Dict[str, Any] = json.load(f)
            return data
        except (json.JSONDecodeError, OSError) as e:
            logger.error("读取 JSON 文件失败 %s: %s", filepath, e)
            return {}

    def WriteJSON(self, filepath: str | Path, data: Dict[str, Any]) -> None:
        """将字典写入 JSON 文件。

        Args:
            filepath: JSON 文件路径。
            data:     待写入的字典数据。
        """
        filepath = Path(filepath)
        # 确保父目录存在
        filepath.parent.mkdir(parents=True, exist_ok=True)
        try:
            with filepath.open("w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info("JSON 文件已写入: %s", filepath)
        except OSError as e:
            logger.error("写入 JSON 文件失败 %s: %s", filepath, e)

    # ------------------------------------------------------------------
    # 数据库 JSON（便捷方法，指向 database_path）
    # ------------------------------------------------------------------

    def ReadDatabase(self) -> Dict[str, Any]:
        """读取数据库 JSON 文件。

        Returns:
            数据库字典。文件不存在或未配置时返回空字典。
        """
        if self.database_path is None:
            logger.warning("数据库路径未配置（database_name 为 None）")
            return {}
        return self.ReadJSON(self.database_path)

    def WriteDatabase(self, data: Dict[str, Any]) -> None:
        """将数据写入数据库 JSON 文件。

        Args:
            data: 待写入的字典数据。
        """
        if self.database_path is None:
            logger.warning("数据库路径未配置（database_name 为 None），跳过写入")
            return
        self.WriteJSON(self.database_path, data)

    # ------------------------------------------------------------------
    # 路径工具
    # ------------------------------------------------------------------

    def ToAbsPath(self, path: str | Path) -> Path:
        """将路径转换为绝对路径。

        若输入为相对路径，则拼接 root_dir 后解析为绝对路径。

        Args:
            path: 原始路径（相对或绝对）。

        Returns:
            绝对路径 Path 对象。
        """
        p = Path(path)
        if p.is_absolute():
            return p.resolve()
        return (self.root_dir / p).resolve()

    def _CreateDirPath(self, path: str | Path) -> Path:
        """创建目录（如果不存在），并返回 Path 对象。

        Args:
            path: 待创建的目录路径。

        Returns:
            目录的 Path 对象。
        """
        p = Path(path)
        p.mkdir(parents=True, exist_ok=True)
        logger.debug("目录已确认存在: %s", p)
        return p

    # ------------------------------------------------------------------
    # Excel 操作
    # ------------------------------------------------------------------

    def ReadExcel(self, filepath: str | Path, sheet_name: int = 0) -> pd.DataFrame:
        """读取 Excel 文件并返回 DataFrame。

        Args:
            filepath:    Excel 文件路径。
            sheet_name:  工作表名称或索引，默认 0（第一张表）。

        Returns:
            包含表格数据的 DataFrame。文件不存在时返回空 DataFrame。
        """
        filepath = Path(filepath)
        if not filepath.exists():
            logger.warning("Excel 文件不存在: %s", filepath)
            return pd.DataFrame()
        try:
            df: pd.DataFrame = pd.read_excel(filepath, sheet_name=sheet_name)
            logger.info("Excel 文件已读取: %s （sheet=%s）", filepath, sheet_name)
            return df
        except Exception as e:
            logger.error("读取 Excel 文件失败 %s: %s", filepath, e)
            return pd.DataFrame()

    def WriteExcel(self, df: pd.DataFrame, filepath: str | Path, sheet_name: str = "Sheet1") -> None:
        """将 DataFrame 写入 Excel 文件。

        Args:
            df:         待写入的 DataFrame。
            filepath:    Excel 文件路径。
            sheet_name:  工作表名称，默认 "Sheet1"。
        """
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)
        try:
            # 使用 openpyxl 引擎写入 .xlsx 文件
            df.to_excel(filepath, sheet_name=sheet_name, index=False, engine="openpyxl")
            logger.info("Excel 文件已写入: %s （sheet=%s）", filepath, sheet_name)
        except Exception as e:
            logger.error("写入 Excel 文件失败 %s: %s", filepath, e)

    def SaveToExcel(
        self,
        dataframe: pd.DataFrame,
        filename: str,
        mode: str = "w",
        sheet_name: str = "Sheet1",
    ) -> None:
        """将 DataFrame 保存到 excel_dir 目录下的 Excel 文件。

        Args:
            dataframe:  待保存的 DataFrame。
            filename:   文件名（如 "output.xlsx"）。
            mode:       写入模式，'w' 覆盖写入，'a' 追加写入。默认 'w'。
            sheet_name: 工作表名称，默认 "Sheet1"。
        """
        filepath = self.excel_dir / filename
        if mode == "a" and filepath.exists():
            # 追加模式：先读取已有文件，再写入新 sheet
            try:
                with pd.ExcelWriter(filepath, engine="openpyxl", mode="a", if_sheet_exists="overlay") as writer:
                    dataframe.to_excel(writer, sheet_name=sheet_name, index=False)
                logger.info("Excel 已追加写入: %s （sheet=%s）", filepath, sheet_name)
            except Exception as e:
                logger.error("Excel 追加写入失败 %s: %s", filepath, e)
        else:
            self.WriteExcel(dataframe, filepath, sheet_name=sheet_name)

    # ------------------------------------------------------------------
    # HTML 操作
    # ------------------------------------------------------------------

    def ReadHtml(self, filepath: str | Path) -> BeautifulSoup:
        """读取 HTML 文件并返回 BeautifulSoup 对象。

        Args:
            filepath: HTML 文件路径。

        Returns:
            BeautifulSoup 解析对象。文件不存在时返回空 soup。
        """
        filepath = Path(filepath)
        if not filepath.exists():
            logger.warning("HTML 文件不存在: %s", filepath)
            return BeautifulSoup("", "html.parser")
        try:
            with filepath.open("r", encoding="utf-8") as f:
                soup = BeautifulSoup(f.read(), "html.parser")
            logger.info("HTML 文件已读取: %s", filepath)
            return soup
        except (OSError, Exception) as e:
            logger.error("读取 HTML 文件失败 %s: %s", filepath, e)
            return BeautifulSoup("", "html.parser")

    def SaveHtml(self, content: str, filename: str) -> None:
        """将 HTML 内容保存到 html_dir 目录下。

        Args:
            content:  HTML 字符串内容。
            filename: 文件名（如 "page.html"）。
        """
        filepath = self.html_dir / filename
        try:
            # 确保父目录存在
            filepath.parent.mkdir(parents=True, exist_ok=True)
            with filepath.open("w", encoding="utf-8") as f:
                f.write(content)
            logger.info("HTML 文件已保存: %s", filepath)
        except OSError as e:
            logger.error("保存 HTML 文件失败 %s: %s", filepath, e)

    # ------------------------------------------------------------------
    # WebP 图片操作
    # ------------------------------------------------------------------

    def ReadWebp(self, filepath: str | Path) -> Optional[Image.Image]:
        """读取 WebP 图片文件并返回 PIL Image 对象。

        Args:
            filepath: WebP 图片文件路径。

        Returns:
            PIL Image 对象。文件不存在或读取失败时返回 None。
        """
        filepath = Path(filepath)
        if not filepath.exists():
            logger.warning("WebP 图片文件不存在: %s", filepath)
            return None
        try:
            img = Image.open(filepath)
            logger.info("WebP 图片已读取: %s", filepath)
            return img
        except Exception as e:
            logger.error("读取 WebP 图片失败 %s: %s", filepath, e)
            return None

    def SaveWebp(self, content: Image.Image, filename: str) -> None:
        """将 PIL Image 保存为 WebP 图片到 webp_dir 目录下。

        Args:
            content:  PIL Image 对象。
            filename: 文件名（如 "image.webp"）。
        """
        filepath = self.webp_dir / filename
        try:
            filepath.parent.mkdir(parents=True, exist_ok=True)
            content.save(filepath, format="WEBP")
            logger.info("WebP 图片已保存: %s", filepath)
        except Exception as e:
            logger.error("保存 WebP 图片失败 %s: %s", filepath, e)