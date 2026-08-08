# Copyright (c) 2026 ElectriCat
#
# Use of this software is governed by the Business Source License included
# in the LICENSE file.
#
# Change Date: 2030-08-06
#
# On the date above, in accordance with the Business Source License, use
# of this software will be governed by Apache License, Version 2.0.

"""APT 工具函数。

提供列表操作、字典操作、字符串操作、正则匹配、时间格式化等通用工具函数。
"""

from __future__ import annotations

import re
import time
from typing import Any, Optional


# ──────────────────────────────────────────────────────────────────────
# 列表操作
# ──────────────────────────────────────────────────────────────────────


def ListDelDul(lst: list[Any]) -> list[Any]:
    """列表去重，保持元素首次出现顺序。

    Parameters
    ----------
    lst : list[Any]
        输入列表。

    Returns
    -------
    list[Any]
        去重后的列表。
    """
    seen: set[Any] = set()
    result: list[Any] = []
    for item in lst:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def ListSplitByValue(lst: list[Any], value: Any) -> list[list[Any]]:
    """按指定值分割列表。

    Parameters
    ----------
    lst : list[Any]
        输入列表。
    value : Any
        分割依据的值（分割后该值不包含在结果中）。

    Returns
    -------
    list[list[Any]]
        分割后的子列表集合。
    """
    result: list[list[Any]] = []
    current: list[Any] = []
    for item in lst:
        if item == value:
            result.append(current)
            current = []
        else:
            current.append(item)
    result.append(current)
    return result


def ListSameHeadOrder(lst: list[str]) -> list[str]:
    """对相同前缀的字符串进行排序分组。

    Parameters
    ----------
    lst : list[str]
        输入字符串列表。

    Returns
    -------
    list[str]
        按相同前缀排序后的列表。
    """
    return sorted(lst)


def ListEmptyString(lst: list[Any]) -> bool:
    """检查列表是否为空或仅包含空字符串。

    Parameters
    ----------
    lst : list[Any]
        输入列表。

    Returns
    -------
    bool
        列表为空或元素均为空字符串时返回 True，否则返回 False。
    """
    return all(item == "" for item in lst) if lst else True


def ListTranspose(matrix: list[list[Any]]) -> list[list[Any]]:
    """矩阵转置（行转列）。

    Parameters
    ----------
    matrix : list[list[Any]]
        输入矩阵。

    Returns
    -------
    list[list[Any]]
        转置后的矩阵。
    """
    if not matrix:
        return []
    return [list(col) for col in zip(*matrix)]


# ──────────────────────────────────────────────────────────────────────
# 字典操作
# ──────────────────────────────────────────────────────────────────────


def DictTranspose(d: dict[Any, dict[Any, Any]]) -> dict[Any, dict[Any, Any]]:
    """字典转置，交换内外层键。

    将 {outer_key: {inner_key: value}} 转换为 {inner_key: {outer_key: value}}。

    Parameters
    ----------
    d : dict[Any, dict[Any, Any]]
        输入字典。

    Returns
    -------
    dict[Any, dict[Any, Any]]
        转置后的字典。
    """
    result: dict[Any, dict[Any, Any]] = {}
    for outer_key, inner_dict in d.items():
        for inner_key, value in inner_dict.items():
            if inner_key not in result:
                result[inner_key] = {}
            result[inner_key][outer_key] = value
    return result


def Dict2DTranspose(d: dict[Any, dict[Any, Any]]) -> dict[Any, dict[Any, Any]]:
    """二维字典转置（与 DictTranspose 行为一致，别名保持兼容）。

    将 {outer_key: {inner_key: value}} 转换为 {inner_key: {outer_key: value}}。

    Parameters
    ----------
    d : dict[Any, dict[Any, Any]]
        输入二维字典。

    Returns
    -------
    dict[Any, dict[Any, Any]]
        转置后的二维字典。
    """
    return DictTranspose(d)


# ──────────────────────────────────────────────────────────────────────
# 正则匹配
# ──────────────────────────────────────────────────────────────────────


def SearchPattern(pattern: str, string: str) -> Optional[str]:
    """搜索匹配模式，返回第一个匹配结果。

    Parameters
    ----------
    pattern : str
        正则表达式模式。
    string : str
        待搜索字符串。

    Returns
    -------
    str or None
        匹配到的内容，无匹配时返回 None。
    """
    match = re.search(pattern, string)
    return match.group(0) if match else None


def FindAllPattern(pattern: str, string: str) -> list[str]:
    """返回字符串中所有匹配项。

    Parameters
    ----------
    pattern : str
        正则表达式模式。
    string : str
        待搜索字符串。

    Returns
    -------
    list[str]
        所有匹配结果列表。
    """
    return re.findall(pattern, string)


def FindAllPatternInList(pattern: str, lst: list[str]) -> list[str]:
    """在字符串列表中搜索所有匹配。

    Parameters
    ----------
    pattern : str
        正则表达式模式。
    lst : list[str]
        字符串列表。

    Returns
    -------
    list[str]
        所有匹配结果列表。
    """
    result: list[str] = []
    for s in lst:
        matches = re.findall(pattern, s)
        result.extend(matches)
    return result


# ──────────────────────────────────────────────────────────────────────
# 矩阵操作
# ──────────────────────────────────────────────────────────────────────


def GetColumn(matrix: list[list[Any]], col_idx: int) -> list[Any]:
    """获取矩阵指定列。

    Parameters
    ----------
    matrix : list[list[Any]]
        输入矩阵。
    col_idx : int
        列索引（从 0 开始）。

    Returns
    -------
    list[Any]
        指定列的元素列表。
    """
    return [row[col_idx] for row in matrix if col_idx < len(row)]


def ReverseIndex(idx: int, length: int) -> int:
    """逆序索引。

    将正向索引转换为逆向索引（从末尾开始的索引）。

    Parameters
    ----------
    idx : int
        正向索引（从 0 开始）。
    length : int
        序列长度。

    Returns
    -------
    int
        逆向索引。
    """
    return length - 1 - idx


# ──────────────────────────────────────────────────────────────────────
# 字符串操作
# ──────────────────────────────────────────────────────────────────────


def StringDelBefore(string: str, delimiter: str) -> str:
    """删除指定分隔符之前的内容（含分隔符本身）。

    Parameters
    ----------
    string : str
        输入字符串。
    delimiter : str
        分隔符。

    Returns
    -------
    str
        删除分隔符及之前内容后剩余的字符串。
        若分隔符不存在，返回原字符串。
    """
    idx = string.find(delimiter)
    return string[idx + len(delimiter) :] if idx != -1 else string


def StringSplitByPattern(string: str, pattern: str) -> list[str]:
    """按正则模式分割字符串。

    Parameters
    ----------
    string : str
        输入字符串。
    pattern : str
        正则表达式分割模式。

    Returns
    -------
    list[str]
        分割后的字符串列表。
    """
    return re.split(pattern, string)


def MergeString(str1: str, str2: str, delimiter: str = "\n") -> str:
    """合并两个字符串。

    Parameters
    ----------
    str1 : str
        第一个字符串。
    str2 : str
        第二个字符串。
    delimiter : str, optional
        分隔符，默认换行符。

    Returns
    -------
    str
        合并后的字符串。
    """
    return f"{str1}{delimiter}{str2}"


# ──────────────────────────────────────────────────────────────────────
# 时间与路径
# ──────────────────────────────────────────────────────────────────────


def GetFormatTime(fmt: str = "%Y%m%d%H%M%S") -> str:
    """获取当前时间的格式化字符串。

    Parameters
    ----------
    fmt : str, optional
        时间格式字符串，默认 '%Y%m%d%H%M%S'。

    Returns
    -------
    str
        格式化后的时间字符串。
    """
    return time.strftime(fmt, time.localtime())


def GetSimpleCaseName(filepath: str, flag: str = "dirpath") -> str:
    """从文件路径中提取简单名称。

    Parameters
    ----------
    filepath : str
        文件路径。
    flag : str, optional
        提取模式：
        - 'dirpath'：返回文件所在目录名
        - 其他值：返回不带扩展名的文件名。
        默认 'dirpath'。

    Returns
    -------
    str
        提取出的简单名称。
    """
    import os

    if flag == "dirpath":
        return os.path.basename(os.path.dirname(filepath))
    return os.path.splitext(os.path.basename(filepath))[0]