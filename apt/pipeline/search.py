# Copyright (c) 2026 ElectriCat
#
# Use of this software is governed by the Business Source License included
# in the LICENSE file.
#
# Change Date: 2030-08-06
#
# On the date above, in accordance with the Business Source License, use
# of this software will be governed by Apache License, Version 2.0.

"""APT 搜索流水线模块。

提供百度地图 POI 搜索、贝壳找房（新房/二手房）、房天下租房等
外部数据源搜索函数，各函数接收对应客户端实例或自动创建临时实例。
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional, Tuple

import pandas as pd

logger = logging.getLogger(__name__)


def search_baidu_poi(
    query: str,
    region: Optional[str] = None,
    location: Optional[Tuple[float, float]] = None,
    radius: int = 3000,
    tag: Optional[str] = None,
    baidu_api: Optional[Any] = None,
) -> Dict[str, Any]:
    """搜索百度地图 POI 信息。

    使用百度地图 API 搜索指定关键词的 POI 数据，支持按区域或按中心点+半径检索。

    Args:
        query:      搜索关键词，如 "学校"、"医院"、"超市"。
        region:     搜索区域名称，如 "浙江省杭州市"。与 location 二选一。
        location:   中心点坐标 (纬度, 经度)，与 region 二选一。同时提供时优先使用 location。
        radius:     搜索半径（米），默认 3000。仅在提供 location 时有效。
        tag:         POI 分类标签过滤，如 "房地产"、"餐饮"。
        baidu_api:  百度地图 API 客户端实例。为 None 时自动创建临时实例。

    Returns:
        POI 搜索结果字典，包含 results、total 等字段。

    Raises:
        ValueError: 当 query 为空时抛出。
        RuntimeError: 当百度 API 客户端创建失败时抛出。
    """
    if not query or not query.strip():
        raise ValueError("搜索关键词 query 不能为空")

    if baidu_api is None:
        try:
            from ..clients.baidu import BaiduMapAPI
            from ..clients.base import FilePathConfig

            fpc = FilePathConfig(".")
            baidu_api = BaiduMapAPI(fpc)
        except Exception as e:
            raise RuntimeError("百度 API 客户端创建失败，请检查配置") from e

    # 构建搜索参数
    params: Dict[str, Any] = {"query": query.strip(), "radius": radius}

    if location is not None:
        params["location"] = location
        logger.info("百度 POI 搜索: query=%s, location=%s, radius=%dm", query, location, radius)
    elif region is not None:
        params["region"] = region
        logger.info("百度 POI 搜索: query=%s, region=%s", query, region)
    else:
        # 默认区域
        params["region"] = "浙江省杭州市"
        logger.info("百度 POI 搜索: query=%s, region=默认", query)

    if tag is not None:
        params["tag"] = tag

    # 执行搜索
    try:
        result: Dict[str, Any] = baidu_api.search_poi(**params)
        total = result.get("total", 0)
        logger.info("百度 POI 搜索完成，共 %d 条结果", total)
        return result
    except Exception as e:
        logger.error("百度 POI 搜索失败: %s", e)
        return {"results": [], "total": 0}


def search_beike_loupan(
    street_limit: Optional[str] = None,
    price_limit: Optional[str] = None,
    beike_client: Optional[Any] = None,
) -> pd.DataFrame:
    """搜索贝壳新房（楼盘）信息。

    从贝壳找房平台搜索新房楼盘数据，可按区域和价格范围筛选。

    Args:
        street_limit:  区域限制，如 "临平"、"余杭"。为 None 时不限制。
        price_limit:   价格范围限制，如 "0-300"（万元）。为 None 时不限制。
        beike_client:  贝壳找房客户端实例。为 None 时自动创建临时实例。

    Returns:
        包含新房楼盘信息的 DataFrame，列包括名称、地址、价格、户型等。
    """
    if beike_client is None:
        try:
            from ..clients.base import FilePathConfig
            from ..clients.beike import BeiKe

            fpc = FilePathConfig(".")
            beike_client = BeiKe(fpc)
        except Exception as e:
            logger.error("贝壳客户端创建失败: %s", e)
            return pd.DataFrame()

    # 构建搜索参数
    params: Dict[str, Any] = {}

    if street_limit is not None:
        params["street"] = street_limit
    if price_limit is not None:
        params["price"] = price_limit

    logger.info("贝壳新房搜索: %s", params or "无限制")

    try:
        df: pd.DataFrame = beike_client.search_loupan(**params)
        logger.info("贝壳新房搜索完成，获取 %d 条记录", len(df))
        return df
    except Exception as e:
        logger.error("贝壳新房搜索失败: %s", e)
        return pd.DataFrame()


def search_beike_ershoufang(
    street_limit: Optional[str] = None,
    price_limit: Optional[str] = None,
    beike_client: Optional[Any] = None,
) -> pd.DataFrame:
    """搜索贝壳二手房信息。

    从贝壳找房平台搜索二手房数据，可按区域和价格范围筛选。

    Args:
        street_limit:  区域限制，如 "临平"、"余杭"。为 None 时不限制。
        price_limit:   价格范围限制，如 "0-300"（万元）。为 None 时不限制。
        beike_client:  贝壳找房客户端实例。为 None 时自动创建临时实例。

    Returns:
        包含二手房信息的 DataFrame，列包括标题、小区、价格、面积、户型等。
    """
    if beike_client is None:
        try:
            from ..clients.base import FilePathConfig
            from ..clients.beike import BeiKe

            fpc = FilePathConfig(".")
            beike_client = BeiKe(fpc)
        except Exception as e:
            logger.error("贝壳客户端创建失败: %s", e)
            return pd.DataFrame()

    # 构建搜索参数
    params: Dict[str, Any] = {}

    if street_limit is not None:
        params["street"] = street_limit
    if price_limit is not None:
        params["price"] = price_limit

    logger.info("贝壳二手房搜索: %s", params or "无限制")

    try:
        df: pd.DataFrame = beike_client.search_ershoufang(**params)
        logger.info("贝壳二手房搜索完成，获取 %d 条记录", len(df))
        return df
    except Exception as e:
        logger.error("贝壳二手房搜索失败: %s", e)
        return pd.DataFrame()


