# Copyright (c) 2026 ElectriCat
#
# Use of this software is governed by the Business Source License included
# in the LICENSE file.
#
# Change Date: 2030-08-06
#
# On the date above, in accordance with the Business Source License, use
# of this software will be governed by Apache License, Version 2.0.

"""APT 主流程模块。

提供 APT 主类，封装房屋信息采集、POI 检索、地理关系计算和数据导出的
完整分析流水线。各子客户端采用延迟初始化策略，仅在首次使用时创建。
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from ..clients.base import FilePathConfig

logger = logging.getLogger(__name__)


class APT:
    """房屋信息与 POI 信息整合分析主类。

    统筹管理房屋数据采集、POI 检索、地理关系计算和数据导出等完整分析流程。
    内部维护百度地图、浏览器自动化、贝壳找房、房天下等客户端实例，
    均采用延迟初始化策略，仅在首次使用时创建。

    Attributes:
        root_dir:  项目根目录路径。
        config:    运行时配置字典。
    """

    def __init__(self, root_dir: str, config: Optional[Dict[str, Any]] = None) -> None:
        """初始化 APT 主类。

        Args:
            root_dir: 项目根目录路径。
            config:   运行时配置字典，为 None 时使用默认配置。
        """
        self.root_dir: str = root_dir
        self.config: Optional[Dict[str, Any]] = config

        # 子客户端实例（延迟初始化）
        self._baidu: Any = None
        self._browser: Any = None
        self._beike: Any = None
        # 基础文件路径配置
        self._fpc: Optional[FilePathConfig] = None

        logger.info("APT 实例已创建，根目录: %s", root_dir)

    # ------------------------------------------------------------------
    # 延迟初始化客户端
    # ------------------------------------------------------------------

    @property
    def _file_path_config(self) -> FilePathConfig:
        """延迟初始化的 FilePathConfig 实例。"""
        if self._fpc is None:
            self._fpc = FilePathConfig(self.root_dir)
        return self._fpc

    @property
    def _baidu_client(self) -> Any:
        """延迟初始化的百度地图 API 客户端。"""
        if self._baidu is None:
            from ..clients.baidu import BaiduMapAPI

            self._baidu = BaiduMapAPI(self._file_path_config)
        return self._baidu

    @property
    def _browser_client(self) -> Any:
        """延迟初始化的浏览器自动化客户端。"""
        if self._browser is None:
            from ..clients.browser import ChromeDriver

            self._browser = ChromeDriver(self._file_path_config)
        return self._browser

    @property
    def _beike_client(self) -> Any:
        """延迟初始化的贝壳找房客户端。"""
        if self._beike is None:
            from ..clients.beike import BeiKe

            self._beike = BeiKe(self._file_path_config)
        return self._beike

    # ------------------------------------------------------------------
    # 核心方法
    # ------------------------------------------------------------------

    def GetReginAPTInfo(
        self,
        house_info_dict: Dict[str, Any],
        house_info_dfs: Dict[str, pd.DataFrame],
        center: Optional[Tuple[float, float]] = None,
        tag: str = "房地产",
    ) -> pd.DataFrame:
        """获取指定区域、指定中心的房屋信息，并计算地理关系。

        Args:
            house_info_dict: 房屋信息字典，键为小区名，值为房屋详情。
            house_info_dfs:  房屋信息 DataFrame 字典，键为分类名，值为 DataFrame。
            center:          中心点坐标 (纬度, 经度)，为 None 时不计算地理关系。
            tag:             POI 搜索标签，默认 "房地产"。

        Returns:
            整合后的房屋信息 DataFrame，包含地理关系列（若提供了 center）。
        """
        # 分类房屋信息
        apt_info_dict = self.ClassifyHouseToAPT(house_info_dict)

        # 获取 POI 信息
        poi_info, _ = self.GetReginPOIInfo(apt_info_dict, tag=tag)

        # 合并房屋信息与 POI 信息
        result_dfs: List[pd.DataFrame] = []
        for category, df in house_info_dfs.items():
            merged = df.copy()
            if category in poi_info:
                merged["POI_info"] = str(poi_info[category])
            result_dfs.append(merged)

        result = pd.concat(result_dfs, ignore_index=True) if result_dfs else pd.DataFrame()

        # 计算地理关系
        if center is not None and apt_info_dict:
            geo_result = self.CalcGeoRelation(apt_info_dict, center)
            result["geo_relation"] = str(geo_result)

        logger.info("区域 APT 信息整合完成，共 %d 条记录", len(result))
        return result

    def ClassifyHouseToAPT(self, house_info_dict: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """基于小区分类所有房屋信息。

        Args:
            house_info_dict: 房屋信息字典，键为小区名，值为房屋详情。
                             为 None 时返回空字典。

        Returns:
            分类后的房屋信息字典，按小区分组。
        """
        if house_info_dict is None:
            return {}

        classified: Dict[str, Any] = {}
        for community_name, info in house_info_dict.items():
            # 按小区名归类
            if community_name not in classified:
                classified[community_name] = []
            classified[community_name].append(info)

        logger.info("房屋信息分类完成，共 %d 个小区", len(classified))
        return classified

    def GetReginPOIInfo(
        self,
        apt_info_dict: Optional[Dict[str, Any]] = None,
        tag: Optional[str] = None,
    ) -> Tuple[Dict[str, Any], List[Any]]:
        """获取所有小区的 POI 信息。

        Args:
            apt_info_dict: 分类后的小区信息字典。
            tag:           POI 搜索标签，为 None 时使用默认标签。

        Returns:
            (poi_dict, poi_list) 元组：
                poi_dict: 键为小区名，值为该小区 POI 信息。
                poi_list: 所有 POI 信息的扁平列表。
        """
        if apt_info_dict is None:
            return {}, []

        poi_dict: Dict[str, Any] = {}
        poi_list: List[Any] = []

        for community_name, info_list in apt_info_dict.items():
            # 获取小区坐标
            coords = self._extract_coordinates(info_list)
            if coords is None:
                logger.warning("小区 %s 缺少坐标信息，跳过 POI 检索", community_name)
                continue

            # 搜索周边 POI
            try:
                poi_data = self._baidu_client.search_poi(
                    query=tag or "房地产",
                    location=coords,
                    radius=1000,
                )
                poi_dict[community_name] = poi_data
                poi_list.extend(poi_data.get("results", []))
                logger.info("小区 %s POI 检索完成，获取 %d 条结果", community_name, len(poi_data.get("results", [])))
            except Exception as e:
                logger.error("小区 %s POI 检索失败: %s", community_name, e)

        return poi_dict, poi_list

    def CalcGeoRelation(
        self,
        apt_info_dict: Dict[str, Any],
        center: Tuple[float, float],
    ) -> Dict[str, Dict[str, Any]]:
        """计算小区到指定中心的地理关系（距离、方位角、方位）。

        Args:
            apt_info_dict: 分类后的小区信息字典。
            center:        中心点坐标 (纬度, 经度)。

        Returns:
            地理关系字典，键为小区名，值为包含距离、方位角、方位的字典。
        """
        import math

        geo_result: Dict[str, Dict[str, Any]] = {}

        center_lat, center_lng = center

        for community_name, info_list in apt_info_dict.items():
            coords = self._extract_coordinates(info_list)
            if coords is None:
                continue

            lat, lng = coords

            # 计算距离（Haversine 公式）
            dlat = math.radians(lat - center_lat)
            dlng = math.radians(lng - center_lng)
            a = (
                math.sin(dlat / 2) ** 2
                + math.cos(math.radians(center_lat)) * math.cos(math.radians(lat)) * math.sin(dlng / 2) ** 2
            )
            distance = 2 * 6371000 * math.asin(math.sqrt(a))  # 地球半径 6371km

            # 计算方位角
            y = math.sin(dlng) * math.cos(math.radians(lat))
            x = math.cos(math.radians(center_lat)) * math.sin(math.radians(lat)) - math.sin(
                math.radians(center_lat)
            ) * math.cos(math.radians(lat)) * math.cos(math.radians(dlng))
            bearing = (math.degrees(math.atan2(y, x)) + 360) % 360

            # 方位角转文字方位
            directions = ["北", "东北", "东", "东南", "南", "西南", "西", "西北"]
            direction_idx = round(bearing / 45) % 8
            direction = directions[direction_idx]

            geo_result[community_name] = {
                "distance_m": round(distance, 2),
                "bearing": round(bearing, 2),
                "direction": direction,
            }

        logger.info("地理关系计算完成，共 %d 个小区", len(geo_result))
        return geo_result

    def ExportToExcel(
        self,
        df: pd.DataFrame,
        output_path: Optional[str] = None,
        mode: str = "MV",
    ) -> str:
        """导出数据到 Excel。

        Args:
            df:           待导出的 DataFrame。
            output_path:  导出文件路径，为 None 时自动生成。
            mode:         输出模式，如 "MV"、"VA"、"VVc" 等。

        Returns:
            导出文件的绝对路径。
        """
        from .export import export_to_excel

        if output_path is None:
            filename = f"APT_Result_{mode}.xlsx"
            output_path = str(self._file_path_config.excel_dir / filename)

        return export_to_excel(df, output_path, sheet_name=mode)

    def run(self, **kwargs: Any) -> pd.DataFrame:
        """完整流水线：搜索 → 分类 → POI 检索 → 地理计算 → 导出。

        Args:
            **kwargs: 支持以下参数：
                house_info_dict: 房屋信息字典。
                house_info_dfs:  房屋信息 DataFrame 字典。
                center:          中心点坐标 (纬度, 经度)。
                tag:             POI 搜索标签。
                output_path:     导出文件路径。
                mode:            导出模式。

        Returns:
            整合后的房屋信息 DataFrame。
        """
        house_info_dict = kwargs.get("house_info_dict", {})
        house_info_dfs = kwargs.get("house_info_dfs", {})
        center = kwargs.get("center")
        tag = kwargs.get("tag", "房地产")
        output_path = kwargs.get("output_path")
        mode = kwargs.get("mode", "MV")

        logger.info("APT 完整流水线开始执行")

        # 1. 获取区域 APT 信息
        result = self.GetReginAPTInfo(
            house_info_dict=house_info_dict,
            house_info_dfs=house_info_dfs,
            center=center,
            tag=tag,
        )

        # 2. 导出结果
        if not result.empty:
            self.ExportToExcel(result, output_path=output_path, mode=mode)
            logger.info("APT 流水线执行完成，共 %d 条记录，已导出到 Excel", len(result))
        else:
            logger.warning("APT 流水线执行完成，结果为空")

        return result

    # ------------------------------------------------------------------
    # 内部工具方法
    # ------------------------------------------------------------------

    @staticmethod
    def _extract_coordinates(info_list: Any) -> Optional[Tuple[float, float]]:
        """从房屋信息列表中提取坐标。

        Args:
            info_list: 房屋信息列表，每个元素应包含坐标字段。

        Returns:
            (纬度, 经度) 元组，若无法提取坐标则返回 None。
        """
        if not info_list:
            return None

        # 尝试从第一个有效元素中提取坐标
        for item in info_list if isinstance(info_list, list) else [info_list]:
            if isinstance(item, dict):
                lat = item.get("latitude") or item.get("lat")
                lng = item.get("longitude") or item.get("lng") or item.get("lon")
                if lat is not None and lng is not None:
                    return (float(lat), float(lng))
            elif isinstance(item, (tuple, list)) and len(item) >= 2:
                return (float(item[0]), float(item[1]))

        return None