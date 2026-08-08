# Copyright (c) 2026 ElectriCat
#
# Use of this software is governed by the Business Source License included
# in the LICENSE file.
#
# Change Date: 2030-08-06
#
# On the date above, in accordance with the Business Source License, use
# of this software will be governed by Apache License, Version 2.0.

# ╔══════════════════════════════════════════════════════════════════════╗
# ║  废弃声明                                                          ║
# ║                                                                    ║
# ║  本模块（FangTianXiaZuFang）已废弃，不再维护。                     ║
# ║                                                                    ║
# ║  原因：房天下平台长时间未使用，不确定接口是否仍可用。              ║
# ║  替代方案：完全基于贝壳找房（BeiKe）获取新房/二手房数据。          ║
# ║                                                                    ║
# ║  代码保留仅供参考，不保证正常运行。                                ║
# ╚══════════════════════════════════════════════════════════════════════╝

"""房天下（FangTianXia）租房爬虫客户端。（已废弃）

提供 FangTianXiaZuFang 类，用于抓取杭州房天下租房信息。
本模块已废弃，不再维护，请使用贝壳找房（BeiKe）替代。
"""

from __future__ import annotations

import logging
import re
import time
from typing import Any, Optional

import pandas as pd
from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By

from .browser import ChromeDriver

logger = logging.getLogger(__name__)


class FangTianXiaZuFang(ChromeDriver):
    """房天下租房爬虫。

    用于抓取杭州房天下（hz.zu.fang.com）的租房信息，支持按区域、价格、
    面积、租赁类型、户型等条件筛选。继承自 ChromeDriver，复用浏览器
    生命周期管理、页面导航、滚动、CAPTCHA 处理等功能。

    Attributes:
        DISTRICTS:         杭州行政区划代码映射。
        STREETS_LINPING:   临平区街道代码映射。
        STREETS_YUHANG:    余杭区街道代码映射。
        STREETS_XIAOSHAN:  萧山区街道代码映射。
        RENT_TYPE:         租赁类型映射。
        ROOM_NUM:          户型（居室数）映射。
    """

    # 杭州行政区代码（房天下租房 URL 编码）
    DISTRICTS: dict[str, str] = {
        "拱墅区": "g36",
        "西湖区": "g37",
        "上城区": "g38",
        "下城区": "g39",
        "江干区": "g40",
        "滨江区": "g33",
        "余杭区": "g41",
        "萧山区": "g34",
        "钱塘区": "g46",
        "临平区": "g31",
        "富阳区": "g35",
        "临安区": "g42",
    }

    # 临平区街道代码
    STREETS_LINPING: dict[str, str] = {
        "临平": "g311",
        "南苑": "g312",
        "东湖": "g313",
        "星桥": "g314",
        "乔司": "g315",
        "运河": "g316",
        "崇贤": "g317",
        "塘栖": "g318",
        "仁和": "g319",
    }

    # 余杭区街道代码
    STREETS_YUHANG: dict[str, str] = {
        "余杭": "g411",
        "闲林": "g412",
        "仓前": "g413",
        "五常": "g414",
        "中泰": "g415",
        "良渚": "g416",
        "瓶窑": "g417",
        "径山": "g418",
    }

    # 萧山区街道代码
    STREETS_XIAOSHAN: dict[str, str] = {
        "城厢": "g341",
        "北干": "g342",
        "蜀山": "g343",
        "新塘": "g344",
        "闻堰": "g345",
        "宁围": "g346",
        "新街": "g347",
        "靖江": "g348",
    }

    # 租赁类型
    RENT_TYPE: dict[str, str] = {
        "整租": "d1",
        "合租": "d2",
        "主卧": "d3",
        "次卧": "d4",
    }

    # 户型（居室数）
    ROOM_NUM: dict[str, str] = {
        "一室": "r1",
        "二室": "r2",
        "三室": "r3",
        "四室": "r4",
        "五室及以上": "r5",
    }

    def __init__(
        self,
        root_dir: str,
        base_url: str = "https://hz.zu.fang.com/",
        log_level: str = "INFO",
        database_name: str = "FangTianXia_ZuFang",
        **kwargs: Any,
    ) -> None:
        """初始化房天下租房爬虫。

        Args:
            root_dir:       项目根目录路径。
            base_url:       房天下杭州租房基础 URL，默认 "https://hz.zu.fang.com/"。
            log_level:      日志级别，默认 "INFO"。
            database_name:  数据库文件名，默认 "FangTianXia_ZuFang"。
            **kwargs:       传递给 ChromeDriver 的其他参数。
        """
        super().__init__(
            root_dir=root_dir,
            base_url=base_url,
            log_level=log_level,
            database_name=database_name,
            **kwargs,
        )

    # ------------------------------------------------------------------
    # 搜索入口
    # ------------------------------------------------------------------

    def search(
        self,
        street_limit: Optional[list[str]] = None,
        price_limit: Optional[tuple[Optional[int], Optional[int]]] = None,
        square_limit: Optional[tuple[Optional[int], Optional[int]]] = None,
        rent_type_limit: Optional[list[str]] = None,
        room_num_limit: Optional[list[str]] = None,
    ) -> pd.DataFrame:
        """搜索杭州租房信息。

        按指定条件在房天下租房频道搜索房源，支持多区域并行爬取、
        自动翻页、以及结果筛选。

        Args:
            street_limit:     限制搜索的街道列表，如 ["临平", "乔司"]。
                               为 None 时搜索所有临平区街道。
            price_limit:      月租金限制（元），(最低, 最高)，
                               None 表示不限制。
            square_limit:     面积限制（平方米），(最低, 最高)，
                               None 表示不限制。
            rent_type_limit:  租赁类型限制，如 ["整租", "合租"，
                               为 None 时不限制。
            room_num_limit:   户型限制，如 ["一室", "二室"]，
                               为 None 时不限制。

        Returns:
            包含所有匹配房源信息的 DataFrame。
        """
        all_results: list[dict[str, Any]] = []

        # 确定搜索范围：默认使用临平区街道
        streets = street_limit if street_limit else list(self.STREETS_LINPING.keys())

        for street in streets:
            street_code = self._get_street_code(street)
            if street_code is None:
                self.logger.warning("未知街道: %s，跳过", street)
                continue

            url = f"{self.base_url}house/{street_code}/"
            self.logger.info("正在抓取 %s 区域租房，URL: %s", street, url)

            try:
                self.driver.get(url)
                time.sleep(2)
            except Exception as e:
                self.logger.error("导航到 %s 失败: %s", url, e)
                continue

            page = 1
            while True:
                self.logger.info("正在处理 %s 第 %d 页", street, page)
                try:
                    soup = self.get_soup()
                    page_results = self.parse_zufang_list(soup)
                    all_results.extend(page_results)
                except Exception as e:
                    self.logger.warning("解析 %s 第 %d 页失败: %s", street, page, e)
                    break

                if not self._has_next_page(soup):
                    break
                self._click_next_page()
                page += 1
                time.sleep(2)

        # 转换为 DataFrame
        df = pd.DataFrame(all_results)

        # 应用筛选条件
        if price_limit is not None:
            if price_limit[0] is not None:
                df = df[df["price"] >= price_limit[0]]
            if price_limit[1] is not None:
                df = df[df["price"] <= price_limit[1]]

        if square_limit is not None:
            if square_limit[0] is not None:
                df = df[df["square"] >= square_limit[0]]
            if square_limit[1] is not None:
                df = df[df["square"] <= square_limit[1]]

        if rent_type_limit:
            df = df[df["rent_type"].isin(rent_type_limit)]

        if room_num_limit:
            df = df[df["room_num"].isin(room_num_limit)]

        self.logger.info("搜索完成，共找到 %d 条租房信息", len(df))
        return df

    # ------------------------------------------------------------------
    # 页面解析
    # ------------------------------------------------------------------

    def parse_zufang_list(self, soup: BeautifulSoup) -> list[dict[str, Any]]:
        """解析租房列表页。

        从 BeautifulSoup 对象中提取当前页所有租房信息条目。

        Args:
            soup: 页面 HTML 的 BeautifulSoup 解析对象。

        Returns:
            租房信息字典列表，每项包含标题、价格、面积、户型、地址、链接等字段。
        """
        results: list[dict[str, Any]] = []
        # 房天下租房列表容器
        items = soup.select(".houseList > .list > li")

        for item in items:
            try:
                result = self._parse_list_item(item)
                if result:
                    results.append(result)
            except Exception as e:
                self.logger.warning("解析列表条目失败: %s", e)
                continue

        return results

    def parse_zufang_detail(self, soup: BeautifulSoup) -> dict[str, Any]:
        """解析租房详情页。

        从 BeautifulSoup 对象中提取租房详细信息，包括房源编号、
        发布时间、楼层、装修、朝向、付款方式等。

        Args:
            soup: 详情页 HTML 的 BeautifulSoup 解析对象。

        Returns:
            详细信息字典。
        """
        detail: dict[str, Any] = {}

        try:
            # 房源编号
            code_elem = soup.select_one(".house_code .code")
            if code_elem:
                detail["house_code"] = code_elem.get_text(strip=True)

            # 基本信息表
            info_items = soup.select(".houseInfo .infoItem")
            for item in info_items:
                label_elem = item.select_one(".label")
                value_elem = item.select_one(".value")
                if label_elem and value_elem:
                    label = label_elem.get_text(strip=True).replace("：", "").strip()
                    value = value_elem.get_text(strip=True)
                    detail[label] = value

            # 配套设施
            facilities = soup.select(".facility .facility_item")
            facility_list = []
            for f in facilities:
                if f.get("class") and "active" in f.get("class", []):
                    facility_list.append(f.get_text(strip=True))
            if facility_list:
                detail["facilities"] = "、".join(facility_list)

            # 房源描述
            desc_elem = soup.select_one(".house_desc .content")
            if desc_elem:
                detail["description"] = desc_elem.get_text(strip=True)

            # 小区信息
            community_elem = soup.select_one(".community_name a")
            if community_elem:
                detail["community"] = community_elem.get_text(strip=True)

            # 发布时间
            time_elem = soup.select_one(".house_time .content")
            if time_elem:
                detail["publish_time"] = time_elem.get_text(strip=True)

            # 经纬度
            map_elem = soup.select_one("#map_container")
            if map_elem:
                detail["latitude"] = map_elem.get("data-latitude")
                detail["longitude"] = map_elem.get("data-longitude")

        except Exception as e:
            self.logger.warning("解析详情页失败: %s", e)

        return detail

    # ------------------------------------------------------------------
    # 数据持久化
    # ------------------------------------------------------------------

    def save_to_database(self, df: pd.DataFrame) -> None:
        """将租房数据保存到数据库。

        同时保存为 Excel 文件和 JSON 数据库文件，便于后续分析和查看。

        Args:
            df: 包含租房信息的 DataFrame。
        """
        if df.empty:
            self.logger.warning("无数据可保存")
            return

        # 保存为 Excel
        excel_filename = f"{self.database_name}.xlsx"
        self.SaveToExcel(df, excel_filename)

        # 保存为 JSON
        data = df.to_dict(orient="records")
        json_data: dict[str, Any] = {
            "total": len(data),
            "records": data,
        }
        self.WriteDatabase(json_data)

        self.logger.info(
            "数据已保存，共 %d 条记录（Excel: %s, JSON: %s）",
            len(data),
            self.excel_dir / excel_filename,
            self.database_path,
        )

    # ------------------------------------------------------------------
    # 私有辅助方法
    # ------------------------------------------------------------------

    def _get_street_code(self, street_name: str) -> str | None:
        """根据街道中文名获取房天下 URL 编码。

        Args:
            street_name: 街道中文名。

        Returns:
            URL 编码字符串，未找到时返回 None。
        """
        for mapping in (
            self.STREETS_LINPING,
            self.STREETS_YUHANG,
            self.STREETS_XIAOSHAN,
        ):
            if street_name in mapping:
                return mapping[street_name]
        return None

    def _parse_list_item(self, item) -> dict[str, Any] | None:
        """解析列表页中的单个条目。

        Args:
            item: 单个列表项的 BeautifulSoup Tag 对象。

        Returns:
            解析后的字典，包含标题、价格、面积、户型等字段。
        """
        # 标题与链接
        title_elem = item.select_one(".houseListTitle a")
        if title_elem is None:
            return None
        title = title_elem.get_text(strip=True)
        detail_url = title_elem.get("href", "")
        if detail_url and not detail_url.startswith("http"):
            detail_url = f"https:{detail_url}"

        # 价格（月租金，元）
        price = None
        price_elem = item.select_one(".price")
        if price_elem:
            price_text = price_elem.get_text(strip=True)
            match = re.search(r"(\d+)", price_text)
            if match:
                price = int(match.group(1))

        # 面积（平方米）
        square = None
        square_elem = item.select_one(".area")
        if square_elem:
            square_text = square_elem.get_text(strip=True)
            match = re.search(r"([\d.]+)", square_text)
            if match:
                square = float(match.group(1))

        # 户型（如：3室2厅1卫）
        room_type = ""
        room_elem = item.select_one(".room")
        if room_elem:
            room_type = room_elem.get_text(strip=True)

        # 租赁类型（整租/合租）
        rent_type = ""
        rent_elem = item.select_one(".rent_type")
        if rent_elem:
            rent_type = rent_elem.get_text(strip=True)

        # 地址/区域
        address = ""
        address_elem = item.select_one(".address")
        if address_elem:
            address = address_elem.get_text(strip=True)

        # 朝向
        direction = ""
        direction_elem = item.select_one(".direction")
        if direction_elem:
            direction = direction_elem.get_text(strip=True)

        # 楼层
        floor = ""
        floor_elem = item.select_one(".floor")
        if floor_elem:
            floor = floor_elem.get_text(strip=True)

        # 装修
        decoration = ""
        deco_elem = item.select_one(".decoration")
        if deco_elem:
            decoration = deco_elem.get_text(strip=True)

        return {
            "title": title,
            "price": price,
            "square": square,
            "room_type": room_type,
            "rent_type": rent_type,
            "address": address,
            "direction": direction,
            "floor": floor,
            "decoration": decoration,
            "detail_url": detail_url,
        }

    def _has_next_page(self, soup: BeautifulSoup) -> bool:
        """检查翻页控件中是否存在可用的"下一页"按钮。

        Args:
            soup: 当前页面的 BeautifulSoup 解析对象。

        Returns:
            存在可点击的下一页时返回 True，否则返回 False。
        """
        next_btn = soup.select_one(".pageNav .next")
        if next_btn is None:
            return False
        class_list = next_btn.get("class", [])
        if "disabled" in class_list or "unable" in class_list:
            return False
        return True

    def _click_next_page(self) -> None:
        """点击翻页控件中的"下一页"按钮。

        Raises:
            RuntimeError: 浏览器未启动时抛出。
        """
        if self.driver is None:
            raise RuntimeError("浏览器未启动，请先调用 start()")

        try:
            next_btn = self.driver.find_element(By.CSS_SELECTOR, ".pageNav .next")
            next_btn.click()
            self.logger.debug("已点击下一页")
        except Exception as e:
            self.logger.warning("点击下一页失败: %s", e)