# Copyright (c) 2026 ElectriCat
#
# Use of this software is governed by the Business Source License included
# in the LICENSE file.
#
# Change Date: 2030-08-06
#
# On the date above, in accordance with the Business Source License, use
# of this software will be governed by Apache License, Version 2.0.

"""APT 百度地图 API 客户端模块。

提供 BaiduMapAPI 类，封装百度地图 Web 服务 API 的 POI 搜索、路线规划、
地理编码、逆地理编码、IP 定位、天气查询等常用功能。
"""

from __future__ import annotations

import hashlib
import logging
import math
import time
import urllib.parse
from typing import Any, Dict, List, Optional

import requests

from .base import FilePathConfig

logger = logging.getLogger(__name__)

# =========================================================================
# 常量定义
# =========================================================================

# 常用 POI 类型标签（细分二级分类）
POI_TAGS_DETAIL: Dict[str, List[str]] = {
    "房地产": ["房地产;住宅小区", "房地产;楼宇"],
    "购物": ["购物;购物中心", "购物;超市", "购物;便利店"],
    "教育": ["教育;学校", "教育;幼儿园", "教育;培训机构"],
    "医疗": ["医疗;综合医院", "医疗;专科医院", "医疗;药店"],
    "交通设施": ["交通设施;地铁站", "交通设施;公交车站"],
    "生活服务": ["生活服务;邮局", "生活服务;物流"],
    "餐饮": ["餐饮;中餐厅", "餐饮;快餐厅"],
    "金融": ["金融;银行", "金融;ATM"],
    "文体休闲": ["文体休闲;公园", "文体休闲;体育场馆"],
    "政府机构": ["政府机构;政府机关", "政府机构;行政单位"],
}

# 坐标类型常量
COORD_TYPE_BD09LL = "bd09ll"   # 百度经纬度坐标
COORD_TYPE_BD09MC = "bd09mc"   # 百度墨卡托坐标
COORD_TYPE_GCJ02 = "gcj02"     # 国测局坐标（火星坐标）
COORD_TYPE_WGS84 = "wgs84"     # GPS 原始坐标

# 杭州行政区划编码（百度地图 district_id）
HANGZHOU_DISTRICTS: Dict[str, str] = {
    "上城区": "330102",
    "拱墅区": "330105",
    "西湖区": "330106",
    "滨江区": "330108",
    "萧山区": "330109",
    "余杭区": "330110",
    "富阳区": "330111",
    "临平区": "330113",
    "钱塘区": "330114",
    "临安区": "330112",
    "桐庐县": "330122",
    "淳安县": "330127",
    "建德市": "330182",
}

# 杭州及周边城市（用于搜索范围限定）
HANGZHOU_CITIES: List[str] = [
    "杭州",
    "杭州;上城区",
    "杭州;拱墅区",
    "杭州;西湖区",
    "杭州;滨江区",
    "杭州;萧山区",
    "杭州;余杭区",
    "杭州;富阳区",
    "杭州;临平区",
    "杭州;钱塘区",
    "杭州;临安区",
    "杭州;桐庐县",
    "杭州;淳安县",
    "杭州;建德市",
]


class WebAPIConfig(FilePathConfig):
    """Web API 配置基类。

    提供 Web API 调用的通用配置，包括 API Key / Secret Key 的读取、请求超时和请求间隔控制。
    从 .env 文件中读取 ak_envname 和 sk_envname 对应的环境变量值。

    Attributes:
        host:     API 主机地址。
        ak:       API Key（从 .env 读取）。
        sk:       Secret Key（从 .env 读取，可选，用于签名鉴权）。
        timeout:  HTTP 请求超时时间（秒）。
        wait_time: 请求间隔时间（秒），用于频率控制。
    """

    def __init__(
        self,
        root_dir: str,
        ak_envname: str = "",
        sk_envname: str = "",
        host: str = "",
        database_name: Optional[str] = None,
        log_level: str = "WARNING",
        timeout: int = 30,
        wait_time: float = 1.0,
        **kwargs: Any,
    ) -> None:
        """初始化 WebAPIConfig。

        Args:
            root_dir:      项目根目录。
            ak_envname:    API Key 的环境变量名。
            sk_envname:    Secret Key 的环境变量名。
            host:          API 主机地址。
            database_name:  数据库文件名。
            log_level:      日志级别，默认 "WARNING"。
            timeout:       HTTP 请求超时时间（秒），默认 30。
            wait_time:      请求间隔时间（秒），默认 1.0。
        """
        super().__init__(
            root_dir=root_dir,
            log_level=log_level,
            database_name=database_name,
            has_env=True,
            has_config_dir=False,
            has_json_dir=True,
            has_html_dir=False,
            has_webp_dir=False,
            has_excel_dir=False,
        )
        self.host = host.rstrip("/")
        self.timeout = timeout
        self.wait_time = wait_time

        # 从 .env 读取 API Key 和 Secret Key
        self.ak: str = self._env.get(ak_envname, "") if ak_envname else ""
        self.sk: str = self._env.get(sk_envname, "") if sk_envname else ""

        if not self.ak:
            logger.warning("API Key 未配置（环境变量 %s 为空）", ak_envname)

        self._last_request_time: float = 0.0


class BaiduMapAPI(WebAPIConfig):
    """百度地图 API 封装类。

    提供百度地图 POI 搜索、路线规划、地理编码、逆地理编码、IP 定位、天气查询等功能的封装。
    使用前需在项目根目录的 .env 文件中配置 BAIDU_MAP_AK 和 BAIDU_MAP_SK（可选，用于签名鉴权）。

    典型用法::

        api = BaiduMapAPI(root_dir="/path/to/project")
        result = api.PlaceSearch(query="学校", region="杭州")
        print(result)
    """

    def __init__(
        self,
        root_dir: str,
        ak_envname: str = "BAIDU_MAP_AK",
        sk_envname: str = "BAIDU_MAP_SK",
        host: str = "https://api.map.baidu.com",
        database_name: str = "BaiDuMap",
        log_level: str = "WARNING",
        timeout: int = 30,
        wait_time: float = 1.0,
        **kwargs: Any,
    ) -> None:
        """初始化百度地图 API 客户端。

        Args:
            root_dir:      项目根目录。
            ak_envname:    百度地图 API Key 的环境变量名，默认 "BAIDU_MAP_AK"。
            sk_envname:    百度地图 Secret Key 的环境变量名，默认 "BAIDU_MAP_SK"。
            host:          百度地图 API 主机地址，默认 "https://api.map.baidu.com"。
            database_name:  数据库文件名，默认 "BaiDuMap"。
            log_level:      日志级别，默认 "WARNING"。
            timeout:       HTTP 请求超时时间（秒），默认 30。
            wait_time:      请求间隔时间（秒），默认 1.0。
        """
        super().__init__(
            root_dir=root_dir,
            ak_envname=ak_envname,
            sk_envname=sk_envname,
            host=host,
            database_name=database_name,
            log_level=log_level,
            timeout=timeout,
            wait_time=wait_time,
        )

    # ------------------------------------------------------------------
    # 请求签名与发送
    # ------------------------------------------------------------------

    def _sign_url(self, url: str, params: Dict[str, str]) -> str:
        """对百度地图 API 请求进行签名（SN 校验）。

        根据百度地图 API 鉴权机制，对请求参数按字典序排序后拼接 URL 和 SK 进行 MD5 签名。
        参考：https://lbsyun.baidu.com/faq/api?title=webapi/appendix

        Args:
            url:    API 路径（如 "/place/v2/search"）。
            params: 请求参数字典。

        Returns:
            签名后的 URL 查询字符串（包含 sn 参数）。
        """
        if not self.sk:
            # 无 SK 时不签名，直接拼接 params
            return urllib.parse.urlencode(params)

        # 按 key 字典序排序
        keys = sorted(params.keys())
        query_str = "&".join(f"{k}={params[k]}" for k in keys)
        # 拼接 URL + 查询字符串 + SK
        sign_str = urllib.parse.quote(url + "?" + query_str, safe="/:?=") + self.sk
        # MD5 签名
        sign = hashlib.md5(sign_str.encode("utf-8")).hexdigest()
        # 返回带 sn 的完整查询字符串
        return f"{query_str}&sn={sign}"

    def _request(self, api_path: str, params: Dict[str, str]) -> dict:
        """发送 HTTP GET 请求到百度地图 API。

        自动进行请求频率控制（根据 wait_time 间隔），
        并添加 AK 和 SN 签名（若配置了 SK）。

        Args:
            api_path: API 路径（如 "/place/v2/search"）。
            params:   请求参数字典。

        Returns:
            API 响应 JSON 字典。
        """
        # 请求频率控制
        elapsed = time.time() - self._last_request_time
        if elapsed < self.wait_time:
            time.sleep(self.wait_time - elapsed)

        params["ak"] = self.ak
        query_string = self._sign_url(api_path, params)
        url = f"{self.host}{api_path}?{query_string}"

        logger.debug("请求: %s", url)
        self._last_request_time = time.time()

        try:
            resp = requests.get(url, timeout=self.timeout)
            resp.raise_for_status()
            data: dict = resp.json()
            logger.debug("响应: %s", data)
            return data
        except requests.RequestException as e:
            logger.error("请求失败 %s: %s", url, e)
            return {"status": -1, "message": str(e)}

    # ------------------------------------------------------------------
    # POI 搜索
    # ------------------------------------------------------------------

    def PlaceSearch(
        self,
        query: str,
        region: Optional[str] = None,
        location: Optional[str] = None,
        radius: Optional[int] = None,
        tag: Optional[str] = None,
        scope: int = 2,
        page_num: int = 0,
        page_size: int = 20,
        output: str = "json",
    ) -> dict:
        """POI 搜索（区域搜索或圆形区域搜索）。

        根据 region（行政区划名称）或 location + radius（经纬度 + 半径）进行 POI 搜索。
        region 和 location 至少提供一个，否则接口将返回错误。

        Args:
            query:     搜索关键词（如 "学校"、"地铁站"、"购物中心"）。
            region:    行政区划名称（如 "杭州"、"杭州市西湖区"）。
            location:  中心点坐标（如 "30.274089,120.155079"）。
            radius:    搜索半径（米），仅在提供 location 时有效，默认 3000。
            tag:       POI 类型标签（如 "教育"、"交通设施"），见 POI_TAGS_DETAIL 常量。
            scope:     检索结果详细程度，1 为基本信息，2 为详细信息（默认）。
            page_num:  分页页码，从 0 开始。
            page_size: 每页数量，最大 20。
            output:    返回格式，默认 "json"。

        Returns:
            API 响应字典，包含 "status"、"message"、"total"、"results" 等字段。
        """
        params: Dict[str, str] = {
            "query": query,
            "scope": str(scope),
            "page_num": str(page_num),
            "page_size": str(page_size),
            "output": output,
        }
        if region:
            params["region"] = region
        if location:
            params["location"] = location
            params["radius"] = str(radius if radius is not None else 3000)
        if tag:
            params["tag"] = tag

        return self._request("/place/v2/search", params)

    def RegionSearch(
        self,
        query: str,
        region: str,
        tag: Optional[str] = None,
        scope: int = 2,
        page_num: int = 0,
        page_size: int = 20,
        output: str = "json",
    ) -> dict:
        """行政区划区域 POI 搜索。

        在指定行政区划内搜索 POI 数据，是 PlaceSearch 的简化封装。

        Args:
            query:     搜索关键词。
            region:    行政区划名称（如 "杭州"、"杭州市西湖区"）。
            tag:       POI 类型标签。
            scope:     检索结果详细程度，默认 2。
            page_num:  分页页码，从 0 开始。
            page_size: 每页数量，最大 20。
            output:    返回格式，默认 "json"。

        Returns:
            API 响应字典。
        """
        return self.PlaceSearch(
            query=query,
            region=region,
            tag=tag,
            scope=scope,
            page_num=page_num,
            page_size=page_size,
            output=output,
        )

    def LocationSearch(
        self,
        query: str,
        location: str,
        radius: int = 3000,
        tag: Optional[str] = None,
        scope: int = 2,
        page_num: int = 0,
        page_size: int = 20,
        output: str = "json",
    ) -> dict:
        """圆形区域 POI 搜索。

        以指定经纬度为中心点，在指定半径范围内搜索 POI 数据，是 PlaceSearch 的简化封装。

        Args:
            query:     搜索关键词。
            location:  中心点坐标（如 "30.274089,120.155079"）。
            radius:    搜索半径（米），默认 3000。
            tag:       POI 类型标签。
            scope:     检索结果详细程度，默认 2。
            page_num:  分页页码，从 0 开始。
            page_size: 每页数量，最大 20。
            output:    返回格式，默认 "json"。

        Returns:
            API 响应字典。
        """
        return self.PlaceSearch(
            query=query,
            location=location,
            radius=radius,
            tag=tag,
            scope=scope,
            page_num=page_num,
            page_size=page_size,
            output=output,
        )

    def UidSearch(
        self,
        uid: str,
        scope: int = 2,
        output: str = "json",
    ) -> dict:
        """根据 UID 查询 POI 详情。

        通过百度地图 Place Detail 接口，根据 POI 的唯一标识符获取详细信息。

        Args:
            uid:    POI 的唯一标识符（从 PlaceSearch 结果的 "uid" 字段获取）。
            scope:  检索结果详细程度，默认 2（详细信息）。
            output: 返回格式，默认 "json"。

        Returns:
            API 响应字典。
        """
        params: Dict[str, str] = {
            "uid": uid,
            "scope": str(scope),
            "output": output,
        }
        return self._request("/place/v2/detail", params)

    # ------------------------------------------------------------------
    # 路线规划
    # ------------------------------------------------------------------

    def DirectionDriving(
        self,
        origin: str,
        destination: str,
        tactics: int = 0,
        coord_type: str = "bd09ll",
        ret_coord_type: str = "bd09ll",
    ) -> dict:
        """驾车路线规划。

        根据起点和终点坐标，规划驾车路线，支持多种路线策略。

        Args:
            origin:         起点坐标（如 "30.274089,120.155079"）。
            destination:    终点坐标（如 "30.274089,120.155079"）。
            tactics:        路线策略，0 为默认（推荐路线），1 为少收费，
                            2 为不走高速，3 为距离优先。
            coord_type:     输入坐标类型，默认 "bd09ll"（百度经纬度坐标）。
            ret_coord_type: 返回坐标类型，默认 "bd09ll"。

        Returns:
            API 响应字典，包含路线方案、距离、耗时等信息。
        """
        params: Dict[str, str] = {
            "origin": origin,
            "destination": destination,
            "tactics": str(tactics),
            "coord_type": coord_type,
            "ret_coord_type": ret_coord_type,
        }
        return self._request("/direction/v2/driving", params)

    def DirectionLite(
        self,
        origin: str,
        destination: str,
        coord_type: str = "bd09ll",
        ret_coord_type: str = "bd09ll",
    ) -> dict:
        """轻量级驾车路线规划（DirectionLite 接口）。

        相较于 DirectionDriving，DirectionLite 返回结果更精简，
        适合只需要基本路线信息的场景。

        Args:
            origin:         起点坐标（如 "30.274089,120.155079"）。
            destination:    终点坐标（如 "30.274089,120.155079"）。
            coord_type:     输入坐标类型，默认 "bd09ll"。
            ret_coord_type: 返回坐标类型，默认 "bd09ll"。

        Returns:
            API 响应字典。
        """
        params: Dict[str, str] = {
            "origin": origin,
            "destination": destination,
            "coord_type": coord_type,
            "ret_coord_type": ret_coord_type,
        }
        return self._request("/directionlite/v1/driving", params)

    # ------------------------------------------------------------------
    # 距离测量
    # ------------------------------------------------------------------

    def Distance(
        self,
        origin: str,
        destination: str,
        coord_type: str = "bd09ll",
    ) -> dict:
        """驾车距离矩阵测量。

        计算两点之间的驾车距离和耗时（直线/驾车距离均可通过响应中的字段区分）。

        Args:
            origin:      起点坐标（如 "30.274089,120.155079"）。
            destination: 终点坐标（如 "30.274089,120.155079"）。
            coord_type:  输入坐标类型，默认 "bd09ll"。

        Returns:
            API 响应字典，包含距离和耗时信息。
            注意：参数名使用复数形式（origins / destinations），
            但本方法仅支持单点查询。
        """
        params: Dict[str, str] = {
            "origins": origin,
            "destinations": destination,
            "coord_type": coord_type,
        }
        return self._request("/routematrix/v2/driving", params)

    # ------------------------------------------------------------------
    # 地理编码与逆地理编码
    # ------------------------------------------------------------------

    def Geocode(
        self,
        address: str,
        city: Optional[str] = None,
        ret_coord_type: str = "bd09ll",
    ) -> dict:
        """地理编码（地址转坐标）。

        将结构化地址描述转换为经纬度坐标。

        Args:
            address:        地址描述（如 "杭州市西湖区龙井路1号"）。
            city:           地址所在城市（可选，提供城市名有助于提高解析精度）。
            ret_coord_type: 返回坐标类型，默认 "bd09ll"。

        Returns:
            API 响应字典，包含 "location"（lng / lat）字段。
        """
        params: Dict[str, str] = {
            "address": address,
            "ret_coord_type": ret_coord_type,
        }
        if city:
            params["city"] = city
        return self._request("/geocoding/v3", params)

    def ReverseGeocode(
        self,
        location: str,
        coord_type: str = "bd09ll",
        ret_coord_type: str = "bd09ll",
    ) -> dict:
        """逆地理编码（坐标转地址）。

        将经纬度坐标转换为结构化地址描述。

        Args:
            location:       经纬度坐标（如 "30.274089,120.155079"）。
            coord_type:     输入坐标类型，默认 "bd09ll"。
            ret_coord_type: 返回坐标类型，默认 "bd09ll"。

        Returns:
            API 响应字典，包含地址描述、行政区划等信息。
        """
        params: Dict[str, str] = {
            "location": location,
            "coord_type": coord_type,
            "ret_coord_type": ret_coord_type,
        }
        return self._request("/reverse_geocoding/v3", params)

    # ------------------------------------------------------------------
    # IP 定位
    # ------------------------------------------------------------------

    def IPLocation(
        self,
        ip: Optional[str] = None,
        coor: str = "bd09ll",
    ) -> dict:
        """IP 定位（根据 IP 地址获取位置信息）。

        根据 IP 地址获取其所在的地理位置信息（城市、经纬度等）。
        不传 IP 时自动获取当前公网 IP 的位置信息。

        Args:
            ip:   IP 地址字符串。为 None 时自动检测当前公网 IP 位置。
            coor: 返回坐标类型，默认 "bd09ll"。

        Returns:
            API 响应字典，包含 "address"、"content"（含 point 坐标）等字段。
        """
        params: Dict[str, str] = {"coor": coor}
        if ip:
            params["ip"] = ip
        return self._request("/location/ip", params)

    # ------------------------------------------------------------------
    # 天气查询
    # ------------------------------------------------------------------

    def Weather(
        self,
        district_id: str,
        coord_type: str = "bd09ll",
    ) -> dict:
        """天气查询。

        根据行政区划 ID 查询实时天气和未来天气预报。
        行政区划 ID 可通过 Geocode 接口获取，或参考 HANGZHOU_DISTRICTS 常量。

        Args:
            district_id: 行政区划 ID（如 "330102" 为杭州市上城区）。
            coord_type:  坐标类型，默认 "bd09ll"。

        Returns:
            API 响应字典，包含实时天气、生活指数、预报等信息。
        """
        params: Dict[str, str] = {
            "district_id": district_id,
            "coord_type": coord_type,
        }
        return self._request("/weather/v1", params)

    # ------------------------------------------------------------------
    # 文件分类与批量处理
    # ------------------------------------------------------------------

    def ClassifyJSONFileList(
        self,
        tag: str,
        root_dir: str,
        centers: List[Dict[str, Any]],
    ) -> None:
        """对 POI JSON 文件进行分类。

        遍历 root_dir 下以 tag 命名的 JSON 文件，根据 centers 中的中心点坐标
        对 POI 数据进行分类标注。

        Args:
            tag:      POI 类型标签。
            root_dir: 数据根目录。
            centers:  中心点列表，每个元素为包含 "name" 和 "location" 的字典。
                      location 格式为 "lat,lng"。
        """
        # TODO: 实现 POI JSON 文件分类逻辑
        logger.warning("ClassifyJSONFileList 方法尚未实现完整功能")

    # ------------------------------------------------------------------
    # 静态工具方法
    # ------------------------------------------------------------------

    @staticmethod
    def CalcBearing(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """计算从点 1 到点 2 的方位角（正北方向顺时针，0-360 度）。

        使用 atan2 公式计算两点间的大圆起始方位角。

        Args:
            lat1: 起点纬度。
            lon1: 起点经度。
            lat2: 终点纬度。
            lon2: 终点经度。

        Returns:
            方位角（度），范围 0-360。0 表示正北，90 表示正东，依此类推。
        """
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        lon_diff = math.radians(lon2 - lon1)

        x = math.sin(lon_diff) * math.cos(lat2_rad)
        y = math.cos(lat1_rad) * math.sin(lat2_rad) - math.sin(lat1_rad) * math.cos(lat2_rad) * math.cos(lon_diff)

        bearing = math.degrees(math.atan2(x, y))
        return (bearing + 360) % 360

    @staticmethod
    def CalcDistance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """计算两点之间的球面距离（Haversine 公式）。

        假设地球为理想球体，使用 Haversine 公式计算两点间的大圆距离。

        Args:
            lat1: 起点纬度。
            lon1: 起点经度。
            lat2: 终点纬度。
            lon2: 终点经度。

        Returns:
            两点间距离（米）。
        """
        R = 6371000  # 地球平均半径（米）
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)

        a = math.sin(dlat / 2) ** 2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2) ** 2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return R * c