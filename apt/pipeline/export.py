# Copyright (c) 2026 ElectriCat
#
# Use of this software is governed by the Business Source License included
# in the LICENSE file.
#
# Change Date: 2030-08-06
#
# On the date above, in accordance with the Business Source License, use
# of this software will be governed by Apache License, Version 2.0.

"""APT 导出流水线模块。

提供 Excel、JSON 及完整分析报告导出功能，支持多种输出格式和模式。
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import pandas as pd

logger = logging.getLogger(__name__)


def export_to_excel(
    df: pd.DataFrame,
    output_path: str,
    sheet_name: str = "Sheet1",
    mode: str = "w",
) -> str:
    """导出 DataFrame 到 Excel 文件。

    使用 openpyxl 引擎将 DataFrame 写入 .xlsx 文件，支持覆盖和追加模式。

    Args:
        df:           待导出的 DataFrame。
        output_path:  Excel 文件保存路径。
        sheet_name:   工作表名称，默认 "Sheet1"。
        mode:         写入模式，'w' 覆盖写入，'a' 追加写入。默认 'w'。

    Returns:
        导出文件的绝对路径字符串。

    Raises:
        ValueError: 当 df 为空或 output_path 无效时抛出。
    """
    if df is None or df.empty:
        raise ValueError("导出失败：DataFrame 为空")

    path = Path(output_path)
    if not path.suffix:
        path = path.with_suffix(".xlsx")

    # 确保父目录存在
    path.parent.mkdir(parents=True, exist_ok=True)

    try:
        if mode == "a" and path.exists():
            # 追加模式：写入新 sheet
            with pd.ExcelWriter(path, engine="openpyxl", mode="a", if_sheet_exists="overlay") as writer:
                df.to_excel(writer, sheet_name=sheet_name, index=False)
        else:
            # 覆盖模式
            df.to_excel(path, sheet_name=sheet_name, index=False, engine="openpyxl")

        abs_path = str(path.resolve())
        logger.info("Excel 文件已导出: %s（sheet=%s, mode=%s）", abs_path, sheet_name, mode)
        return abs_path
    except Exception as e:
        logger.error("Excel 导出失败 %s: %s", path, e)
        raise


def export_to_json(data: Union[Dict[str, Any], List[Any], pd.DataFrame], output_path: str) -> str:
    """导出数据到 JSON 文件。

    支持字典、列表或 DataFrame 类型的数据导出为 UTF-8 编码的 JSON 文件。

    Args:
        data:        待导出的数据，支持 dict、list 或 DataFrame。
        output_path: JSON 文件保存路径。

    Returns:
        导出文件的绝对路径字符串。

    Raises:
        ValueError: 当 data 为空时抛出。
        TypeError:  当 data 类型不支持时抛出。
    """
    if data is None:
        raise ValueError("导出失败：数据为空")

    # 统一转换为可序列化的 Python 对象
    if isinstance(data, pd.DataFrame):
        if data.empty:
            raise ValueError("导出失败：DataFrame 为空")
        serializable: Any = data.to_dict(orient="records")
    elif isinstance(data, (dict, list)):
        serializable = data
    else:
        raise TypeError(f"不支持的导出数据类型: {type(data)}")

    path = Path(output_path)
    if not path.suffix:
        path = path.with_suffix(".json")

    path.parent.mkdir(parents=True, exist_ok=True)

    try:
        with path.open("w", encoding="utf-8") as f:
            json.dump(serializable, f, ensure_ascii=False, indent=2)

        abs_path = str(path.resolve())
        logger.info("JSON 文件已导出: %s", abs_path)
        return abs_path
    except (OSError, TypeError) as e:
        logger.error("JSON 导出失败 %s: %s", path, e)
        raise


def export_report(
    apt_result: Union[pd.DataFrame, Dict[str, Any]],
    output_dir: str,
    format: str = "excel",
) -> List[str]:
    """导出完整 APT 分析报告（Excel + JSON）。

    将 APT 分析结果同时导出为 Excel 和 JSON 格式，便于后续分析和存档。

    Args:
        apt_result:  APT 分析结果，支持 DataFrame 或字典格式。
        output_dir:  输出目录路径。
        format:      导出格式，支持 "excel"、"json"、"all"。默认 "excel"。

    Returns:
        已导出文件的绝对路径列表。

    Raises:
        ValueError: 当 apt_result 为空或 format 不支持时抛出。
    """
    if apt_result is None:
        raise ValueError("导出报告失败：分析结果为空")

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    exported_files: List[str] = []

    # 确定基础文件名
    if isinstance(apt_result, pd.DataFrame):
        base_name = "APT_Report"
    elif isinstance(apt_result, dict):
        base_name = apt_result.get("report_name", "APT_Report")
    else:
        base_name = "APT_Report"

    # 导出 Excel
    if format in ("excel", "all"):
        if isinstance(apt_result, pd.DataFrame):
            excel_path = str(output_path / f"{base_name}.xlsx")
            result = export_to_excel(apt_result, excel_path, sheet_name="APT_Report")
            exported_files.append(result)
        elif isinstance(apt_result, dict) and "dataframe" in apt_result:
            df = apt_result["dataframe"]
            if isinstance(df, pd.DataFrame):
                excel_path = str(output_path / f"{base_name}.xlsx")
                result = export_to_excel(df, excel_path, sheet_name="APT_Report")
                exported_files.append(result)
        else:
            logger.warning("Excel 导出跳过：apt_result 不是 DataFrame 或缺少 dataframe 键")

    # 导出 JSON
    if format in ("json", "all"):
        json_path = str(output_path / f"{base_name}.json")
        result = export_to_json(apt_result, json_path)
        exported_files.append(result)

    if not exported_files:
        raise ValueError(f"导出报告失败：不支持的格式 '{format}'，仅支持 'excel'、'json'、'all'")

    logger.info("APT 分析报告导出完成，共 %d 个文件", len(exported_files))
    return exported_files