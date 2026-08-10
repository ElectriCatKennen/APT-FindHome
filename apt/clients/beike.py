# Copyright (c) 2026 ElectriCat
# SPDX-License-Identifier: MIT

import os
import json
import time
import pandas as pd
from typing import List, Dict, Optional, Tuple, Any
from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from .browser import ChromeDriver
from ..checkpoint import CheckpointManager
from ..database import DatabaseManager


class BeiKeLouPan(ChromeDriver):
    """贝壳找房新房楼盘爬虫
    
    用于抓取杭州贝壳找房的新房楼盘信息，支持按区域、价格、面积等条件筛选。
    集成断点续存和 SQLite 数据库存储。
    """
    
    # 杭州行政区列表
    DISTRICTS = {
        '西湖区': 'xihuqu',
        '拱墅区': 'gongshuqu',
        '上城区': 'shangchengqu',
        '滨江区': 'binjiangqu',
        '余杭区': 'yuhangqu',
        '萧山区': 'xiaoshanqu',
        '钱塘区': 'qiantangqu',
        '临平区': 'linpingqu',
        '富阳区': 'fuyangqu',
        '临安区': 'linanqu',
    }
    
    # 临平区街道列表
    STREETS_LINPING = {
        '临平': 'linping',
        '乔司': 'qiaosi',
        '南苑': 'nanyuan',
        '东湖': 'donghu',
        '星桥': 'xingqiao',
        '运河': 'yunhe',
        '崇贤': 'chongxian',
        '仁和': 'renhe',
        '塘栖': 'tangqi',
        '瓶窑': 'pingyao',
        '良渚': 'liangzhu',
    }
    
    # 销售状态
    SALE_STATUS = {
        '在售': 'zaiqi',
        '待售': 'daishou',
        '售罄': 'shouqing',
    }
    
    # 房屋类型
    HOUSE_TYPE = {
        '住宅': 'zhuzhai',
        '别墅': 'bieshu',
        '商业': 'shangye',
        '写字楼': 'xiezilou',
    }
    
    def __init__(
        self,
        root_dir: str,
        base_url: str = 'https://hz.fang.ke.com/loupan/',
        log_level: str = 'INFO',
        database_name: str = 'BeiKe_LouPan',
        **kwargs
    ):
        """初始化贝壳新房爬虫
        
        Args:
            root_dir: 项目根目录
            base_url: 贝壳找房杭州新房URL
            log_level: 日志级别
            database_name: 数据库文件名
            **kwargs: 传递给ChromeDriver的其他参数
        """
        super().__init__(log_level=log_level, **kwargs)
        self.root_dir = root_dir
        self.base_url = base_url
        self.database_name = database_name
        self.data_dir = os.path.join(root_dir, 'data', 'beike')
        os.makedirs(self.data_dir, exist_ok=True)
        self.db_path = os.path.join(self.data_dir, f'{database_name}.json')
        
        # 断点管理器
        self.checkpoint_manager = CheckpointManager(root_dir)
        
        # SQLite 数据库管理器
        sqlite_path = os.path.join(self.data_dir, f'{database_name}.db')
        self.db_manager = DatabaseManager(sqlite_path)
        self._init_db_schema()
        
    def _init_db_schema(self) -> None:
        """初始化 SQLite 数据库表结构。"""
        self.db_manager.create_table("loupan", {
            "id": "INTEGER PRIMARY KEY AUTOINCREMENT",
            "name": "TEXT",
            "street": "TEXT",
            "area_min": "REAL",
            "area_max": "REAL",
            "avg_price": "INTEGER",
            "total_price_min": "REAL",
            "total_price_max": "REAL",
            "sale_status": "TEXT",
            "house_type": "TEXT",
            "developer": "TEXT",
            "property_company": "TEXT",
            "property_fee": "TEXT",
            "green_rate": "TEXT",
            "volume_rate": "TEXT",
            "open_date": "TEXT",
            "delivery_date": "TEXT",
            "address": "TEXT",
            "total_houses": "TEXT",
            "parking_info": "TEXT",
            "detail_url": "TEXT",
            "latitude": "TEXT",
            "longitude": "TEXT",
        })
        
    def search(
        self,
        street_limit: Optional[List[str]] = None,
        sale_status_limit: Optional[List[str]] = None,
        house_type_limit: Optional[List[str]] = None,
        price_limit: Optional[Tuple[Optional[int], Optional[int]]] = None,
        square_limit: Optional[Tuple[Optional[int], Optional[int]]] = None,
        resume: bool = True,
        task_id: str = "",
    ) -> pd.DataFrame:
        """搜索新房楼盘信息
        
        Args:
            street_limit: 限制搜索的街道列表，如 ['临平', '乔司']
            sale_status_limit: 销售状态限制，如 ['在售']
            house_type_limit: 房屋类型限制，如 ['住宅']
            price_limit: 总价限制(万元)，(最低, 最高)，None表示不限制
            square_limit: 面积限制(平方米)，(最低, 最高)，None表示不限制
            resume: 是否启用断点续存，默认 True
            task_id: 任务标识，用于多任务场景的断点隔离。
                     不同参数组合的搜索使用不同 task_id，
                     可各自独立断点续传，互不干扰。
            
        Returns:
            包含所有楼盘信息的DataFrame
        """
        all_results = []
        
        # 确定搜索范围
        streets = street_limit if street_limit else list(self.STREETS_LINPING.keys())
        
        # 断点续存：检查是否有上次未完成的 checkpoint
        # 使用 task_id 做多任务隔离，不同参数组合的搜索互不干扰
        cp_key = "beike_loupan_search"
        start_street_idx = 0
        start_page = 1
        
        if resume:
            checkpoint = self.checkpoint_manager.load(cp_key, task_id=task_id)
            if checkpoint:
                resumed_street = checkpoint.get("street", "")
                resumed_page = checkpoint.get("page", 1)
                if resumed_street in streets:
                    start_street_idx = streets.index(resumed_street)
                    start_page = resumed_page
                    self.logger.info(
                        "检测到断点 [task=%s]，从 %s 第 %d 页继续爬取",
                        task_id or "default", resumed_street, resumed_page
                    )
        
        for street_idx in range(start_street_idx, len(streets)):
            street = streets[street_idx]
            street_code = self.STREETS_LINPING[street]
            url = f"{self.base_url}{street_code}/"
            
            self.logger.info(f"正在抓取 {street} 区域，URL: {url}")
            self.driver.get(url)
            time.sleep(2)
            
            # 处理翻页（从断点指定的页码开始）
            page = start_page if street_idx == start_street_idx else 1
            while True:
                self.logger.info(f"正在处理第 {page} 页")
                
                soup = BeautifulSoup(self.driver.page_source, 'html.parser')
                page_results = self.parse_loupan_list(soup)
                all_results.extend(page_results)
                
                # 检查是否有下一页
                if not self._has_next_page(soup):
                    break
                    
                self._click_next_page()
                page += 1
                time.sleep(2)
                
                # 保存断点（每翻一页保存一次，确保中断后可从当前页恢复）
                if resume:
                    self.checkpoint_manager.save(cp_key, {
                        "street": street,
                        "page": page,
                    }, task_id=task_id)
            
            # 该街道完成后，重置页码（下个街道从第1页开始）
            start_page = 1
        
        # 所有街道完成，清除断点
        if resume:
            if task_id:
                self.checkpoint_manager.clear_task(task_id)
            else:
                self.checkpoint_manager.clear(cp_key)
        
        # 转换为DataFrame
        df = pd.DataFrame(all_results)
        
        # 应用筛选条件
        if sale_status_limit:
            df = df[df['sale_status'].isin(sale_status_limit)]
        if house_type_limit:
            df = df[df['house_type'].isin(house_type_limit)]
        if price_limit and price_limit[0] is not None:
            df = df[df['total_price_min'] >= price_limit[0]]
        if price_limit and price_limit[1] is not None:
            df = df[df['total_price_max'] <= price_limit[1]]
        if square_limit and square_limit[0] is not None:
            df = df[df['area_min'] >= square_limit[0]]
        if square_limit and square_limit[1] is not None:
            df = df[df['area_max'] <= square_limit[1]]
        
        self.logger.info(f"搜索完成，共找到 {len(df)} 个楼盘")
        return df
    
    def parse_loupan_list(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """解析新房列表页
        
        Args:
            soup: BeautifulSoup对象
            
        Returns:
            楼盘信息列表
        """
        results = []
        items = soup.select('.resblock-list > li')
        
        for item in items:
            try:
                # 基本信息提取
                name_elem = item.select_one('.resblock-name a')
                name = name_elem.get_text(strip=True) if name_elem else ''
                detail_url = name_elem.get('href') if name_elem else ''
                
                area_elem = item.select_one('.resblock-area span')
                area_text = area_elem.get_text(strip=True) if area_elem else ''
                
                price_elem = item.select_one('.main-price .number')
                price_text = price_elem.get_text(strip=True) if price_elem else ''
                
                total_price_elem = item.select_one('.second-price')
                total_price_text = total_price_elem.get_text(strip=True) if total_price_elem else ''
                
                location_elem = item.select_one('.resblock-location')
                location_text = location_elem.get_text(strip=True) if location_elem else ''
                
                # 提取详细信息
                if detail_url:
                    self.driver.get(detail_url if detail_url.startswith('http') else f'https:{detail_url}')
                    time.sleep(1)
                    detail_soup = BeautifulSoup(self.driver.page_source, 'html.parser')
                    detail_info = self.parse_loupan_detail(detail_soup)
                else:
                    detail_info = {}
                
                # 解析面积范围
                area_min, area_max = self._parse_area(area_text)
                
                # 解析价格
                avg_price = self._parse_price(price_text)
                total_min, total_max = self._parse_total_price(total_price_text)
                
                result = {
                    'name': name,
                    'street': location_text.split('|')[0].strip() if '|' in location_text else location_text,
                    'area_min': area_min,
                    'area_max': area_max,
                    'avg_price': avg_price,
                    'total_price_min': total_min,
                    'total_price_max': total_max,
                    'detail_url': detail_url,
                }
                result.update(detail_info)
                
                results.append(result)
                
            except Exception as e:
                self.logger.warning(f"解析楼盘信息失败: {e}")
                continue
                
        return results
    
    def parse_loupan_detail(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """解析新房详情页
        
        Args:
            soup: BeautifulSoup对象
            
        Returns:
            详细信息字典
        """
        detail = {}
        
        try:
            # 销售状态
            status_elem = soup.select_one('.status')
            detail['sale_status'] = status_elem.get_text(strip=True) if status_elem else ''
            
            # 物业类型
            type_elem = soup.select_one('.resblock-brief-detail .row:contains("物业类型") .value')
            if type_elem:
                detail['house_type'] = type_elem.get_text(strip=True)
            
            # 开发商
            developer_elem = soup.select_one('.resblock-brief-detail .row:contains("开") .value')
            if developer_elem:
                detail['developer'] = developer_elem.get_text(strip=True)
            
            # 物业公司
            property_elem = soup.select_one('.resblock-brief-detail .row:contains("物业") .value')
            if property_elem:
                detail['property_company'] = property_elem.get_text(strip=True)
            
            # 物业费
            fee_elem = soup.select_one('.resblock-brief-detail .row:contains("物业费") .value')
            if fee_elem:
                detail['property_fee'] = fee_elem.get_text(strip=True)
            
            # 绿化率
            green_elem = soup.select_one('.resblock-brief-detail .row:contains("绿化率") .value')
            if green_elem:
                detail['green_rate'] = green_elem.get_text(strip=True)
            
            # 容积率
            volume_elem = soup.select_one('.resblock-brief-detail .row:contains("容积率") .value')
            if volume_elem:
                detail['volume_rate'] = volume_elem.get_text(strip=True)
            
            # 开盘时间
            open_elem = soup.select_one('.resblock-brief-detail .row:contains("开盘时间") .value')
            if open_elem:
                detail['open_date'] = open_elem.get_text(strip=True)
            
            # 交房时间
            delivery_elem = soup.select_one('.resblock-brief-detail .row:contains("交房时间") .value')
            if delivery_elem:
                detail['delivery_date'] = delivery_elem.get_text(strip=True)
            
            # 地址
            address_elem = soup.select_one('.resblock-location-wraper .address')
            if address_elem:
                detail['address'] = address_elem.get_text(strip=True)
            
            # 总户数
            total_house_elem = soup.select_one('.resblock-brief-detail .row:contains("总户数") .value')
            if total_house_elem:
                detail['total_houses'] = total_house_elem.get_text(strip=True)
            
            # 车位信息
            parking_elem = soup.select_one('.resblock-brief-detail .row:contains("停车位") .value')
            if parking_elem:
                detail['parking_info'] = parking_elem.get_text(strip=True)
                
        except Exception as e:
            self.logger.warning(f"解析详情页失败: {e}")
        
        return detail
    
    def save_to_database(self, df: pd.DataFrame) -> None:
        """保存数据到 JSON 和 SQLite 数据库。
        
        同时写入 JSON和 SQLite。SQLite 使用 WAL 模式，
        意外中断时不会损坏数据。
        
        Args:
            df: 要保存的 DataFrame。
        """
        data = df.to_dict(orient='records')
        
        # 写入 JSON（兼容旧版）
        with open(self.db_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        self.logger.info(f"JSON 已保存到 {self.db_path}，共 {len(data)} 条记录")
        
        # 写入 SQLite（事务安全）
        self.save_to_sqlite(data)
    
    def save_to_sqlite(self, records: List[Dict[str, Any]]) -> None:
        """保存数据到 SQLite 数据库。
        
        使用事务批量写入，确保意外中断时数据安全。
        
        Args:
            records: 数据字典列表。
        """
        if not records:
            return
        
        # 清空旧数据后重新写入（全量覆盖模式）
        self.db_manager.drop_table("loupan")
        self._init_db_schema()
        self.db_manager.append_batch("loupan", records)
        
        count = self.db_manager.count("loupan")
        self.logger.info(f"SQLite 已保存到 {self.db_manager.db_path}，共 {count} 条记录")
    
    def _has_next_page(self, soup: BeautifulSoup) -> bool:
        """检查是否有下一页"""
        next_page = soup.select_one('.page-wrap .next')
        if next_page and 'disabled' not in next_page.get('class', []):
            return True
        return False
    
    def _click_next_page(self) -> None:
        """点击下一页"""
        try:
            next_btn = self.driver.find_element(By.CSS_SELECTOR, '.page-wrap .next')
            next_btn.click()
        except Exception as e:
            self.logger.warning(f"点击下一页失败: {e}")
    
    def _parse_area(self, area_text: str) -> Tuple[Optional[int], Optional[int]]:
        """解析面积范围"""
        import re
        area_text = area_text.replace('建面 ', '').replace('㎡', '').strip()
        
        if '-' in area_text:
            parts = area_text.split('-')
            try:
                return int(float(parts[0].strip())), int(float(parts[1].strip()))
            except:
                return None, None
        elif area_text:
            try:
                val = int(float(area_text.strip()))
                return val, val
            except:
                return None, None
        return None, None
    
    def _parse_price(self, price_text: str) -> Optional[int]:
        """解析均价"""
        import re
        match = re.search(r'(\d+)', price_text)
        if match:
            return int(match.group(1))
        return None
    
    def _parse_total_price(self, price_text: str) -> Tuple[Optional[int], Optional[int]]:
        """解析总价范围"""
        import re
        price_text = price_text.replace('总价', '').replace('万', '').strip()
        
        if '-' in price_text:
            parts = price_text.split('-')
            try:
                return int(float(parts[0].strip())), int(float(parts[1].strip()))
            except:
                return None, None
        elif price_text:
            try:
                val = int(float(price_text.strip()))
                return val, val
            except:
                return None, None
        return None, None


class BeiKeErShouFang(BeiKeLouPan):
    """贝壳找房二手房爬虫
    
    用于抓取杭州贝壳找房的二手房信息，支持按区域、价格、面积等条件筛选
    """
    
    def __init__(
        self,
        root_dir: str,
        base_url: str = 'https://hz.ke.com/ershoufang/',
        database_name: str = 'BeiKe_ErShouFang',
        **kwargs
    ):
        """初始化贝壳二手房爬虫
        
        Args:
            root_dir: 项目根目录
            base_url: 贝壳找房杭州二手房URL
            database_name: 数据库文件名
            **kwargs: 传递给ChromeDriver的其他参数
        """
        super().__init__(root_dir, base_url, database_name=database_name, **kwargs)
        self.community_db_path = os.path.join(self.data_dir, 'BeiKe_Community.json')
    
    def search(
        self,
        street_limit: Optional[List[str]] = None,
        price_limit: Optional[Tuple[Optional[int], Optional[int]]] = None,
        square_limit: Optional[Tuple[Optional[int], Optional[int]]] = None,
        room_limit: Optional[List[str]] = None,
    ) -> pd.DataFrame:
        """搜索二手房信息
        
        Args:
            street_limit: 限制搜索的街道列表，如 ['临平', '乔司']
            price_limit: 总价限制(万元)，(最低, 最高)，None表示不限制
            square_limit: 面积限制(平方米)，(最低, 最高)，None表示不限制
            room_limit: 房型限制，如 ['3室', '4室']
            
        Returns:
            包含所有二手房信息的DataFrame
        """
        all_results = []
        
        # 确定搜索范围
        streets = street_limit if street_limit else list(self.STREETS_LINPING.keys())
        
        for street in streets:
            street_code = self.STREETS_LINPING[street]
            url = f"{self.base_url}{street_code}/"
            
            self.logger.info(f"正在抓取 {street} 区域二手房，URL: {url}")
            self.driver.get(url)
            time.sleep(2)
            
            # 处理翻页
            page = 1
            while True:
                self.logger.info(f"正在处理第 {page} 页")
                
                soup = BeautifulSoup(self.driver.page_source, 'html.parser')
                page_results = self.parse_ershoufang_list(soup)
                all_results.extend(page_results)
                
                # 检查是否有下一页
                if not self._has_next_page(soup):
                    break
                    
                self._click_next_page()
                page += 1
                time.sleep(2)
        
        # 转换为DataFrame
        df = pd.DataFrame(all_results)
        
        # 应用筛选条件
        if price_limit and price_limit[0] is not None:
            df = df[df['total_price'] >= price_limit[0]]
        if price_limit and price_limit[1] is not None:
            df = df[df['total_price'] <= price_limit[1]]
        if square_limit and square_limit[0] is not None:
            df = df[df['square'] >= square_limit[0]]
        if square_limit and square_limit[1] is not None:
            df = df[df['square'] <= square_limit[1]]
        if room_limit:
            df = df[df['room_type'].isin(room_limit)]
        
        self.logger.info(f"搜索完成，共找到 {len(df)} 套二手房")
        return df
    
    def parse_ershoufang_list(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """解析二手房列表页
        
        Args:
            soup: BeautifulSoup对象
            
        Returns:
            二手房信息列表
        """
        results = []
        items = soup.select('.sellListContent li')
        
        for item in items:
            try:
                # 基本信息提取
                title_elem = item.select_one('.title a')
                title = title_elem.get_text(strip=True) if title_elem else ''
                detail_url = title_elem.get('href') if title_elem else ''
                
                house_info_elem = item.select_one('.houseInfo')
                house_info = house_info_elem.get_text(strip=True) if house_info_elem else ''
                
                position_elem = item.select_one('.positionInfo')
                position_info = position_elem.get_text(strip=True) if position_elem else ''
                
                total_price_elem = item.select_one('.totalPrice')
                total_price_text = total_price_elem.get_text(strip=True) if total_price_elem else ''
                
                unit_price_elem = item.select_one('.unitPrice')
                unit_price_text = unit_price_elem.get_text(strip=True) if unit_price_elem else ''
                
                follow_elem = item.select_one('.followInfo')
                follow_info = follow_elem.get_text(strip=True) if follow_elem else ''
                
                # 提取详细信息
                if detail_url:
                    self.driver.get(detail_url if detail_url.startswith('http') else f'https:{detail_url}')
                    time.sleep(1)
                    detail_soup = BeautifulSoup(self.driver.page_source, 'html.parser')
                    detail_info = self.parse_ershoufang_detail(detail_soup)
                else:
                    detail_info = {}
                
                # 解析基本信息
                parsed = self._parse_house_info(house_info)
                total_price = self._parse_total_price_ershou(total_price_text)
                unit_price = self._parse_unit_price(unit_price_text)
                
                # 提取小区名称
                community = title.split(' ')[0] if ' ' in title else title
                
                result = {
                    'title': title,
                    'community': community,
                    'room_type': parsed.get('room_type', ''),
                    'floor': parsed.get('floor', ''),
                    'year': parsed.get('year', ''),
                    'square': parsed.get('square', None),
                    'direction': parsed.get('direction', ''),
                    'total_price': total_price,
                    'unit_price': unit_price,
                    'position_info': position_info,
                    'follow_info': follow_info,
                    'detail_url': detail_url,
                }
                result.update(detail_info)
                
                results.append(result)
                
            except Exception as e:
                self.logger.warning(f"解析二手房信息失败: {e}")
                continue
                
        return results
    
    def parse_ershoufang_detail(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """解析二手房详情页
        
        Args:
            soup: BeautifulSoup对象
            
        Returns:
            详细信息字典
        """
        detail = {}
        
        try:
            # 小区名称
            community_elem = soup.select_one('.communityName a')
            if community_elem:
                detail['community'] = community_elem.get_text(strip=True)
            
            # 区域
            area_elem = soup.select_one('.areaName .info')
            if area_elem:
                detail['district'] = area_elem.get_text(strip=True)
            
            # 基本属性
            content = soup.select_one('.base .content')
            if content:
                rows = content.select('.row')
                for row in rows:
                    label = row.select_one('.label')
                    value = row.select('.value')
                    if label and value:
                        label_text = label.get_text(strip=True)
                        value_text = ' '.join([v.get_text(strip=True) for v in value])
                        detail[label_text] = value_text
            
            # 交易属性
            transaction = soup.select_one('.transaction .content')
            if transaction:
                rows = transaction.select('.row')
                for row in rows:
                    label = row.select_one('.label')
                    value = row.select_one('.value')
                    if label and value:
                        label_text = label.get_text(strip=True)
                        value_text = value.get_text(strip=True)
                        detail[label_text] = value_text
            
            # 电梯
            elevator_elem = soup.select_one('.base .content .elevator .value')
            if elevator_elem:
                detail['elevator'] = elevator_elem.get_text(strip=True)
            
            # 装修
            decoration_elem = soup.select_one('.base .content .decoration .value')
            if decoration_elem:
                detail['decoration'] = decoration_elem.get_text(strip=True)
                
        except Exception as e:
            self.logger.warning(f"解析二手房详情失败: {e}")
        
        return detail
    
    def search_community(self, community_name: str) -> Dict[str, Any]:
        """搜索小区信息
        
        Args:
            community_name: 小区名称
            
        Returns:
            小区信息字典
        """
        url = f"{self.base_url}rs{community_name}/"
        self.logger.info(f"搜索小区: {community_name}, URL: {url}")
        
        self.driver.get(url)
        time.sleep(2)
        
        soup = BeautifulSoup(self.driver.page_source, 'html.parser')
        
        # 查找第一个搜索结果
        result = {}
        items = soup.select('.clear > li')
        
        if items:
            first_item = items[0]
            name_elem = first_item.select_one('.title a')
            if name_elem:
                result['name'] = name_elem.get_text(strip=True)
                detail_url = name_elem.get('href')
                result['url'] = detail_url
                
                # 进入详情页
                self.driver.get(detail_url if detail_url.startswith('http') else f'https:{detail_url}')
                time.sleep(1)
                detail_soup = BeautifulSoup(self.driver.page_source, 'html.parser')
                
                # 解析小区详情
                result = self._parse_community_detail(detail_soup, result)
        
        return result
    
    def save_community_db(self, data: List[Dict[str, Any]]) -> None:
        """保存小区信息到数据库
        
        Args:
            data: 小区数据列表
        """
        with open(self.community_db_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        self.logger.info(f"小区数据已保存到 {self.community_db_path}，共 {len(data)} 条记录")
    
    def _parse_house_info(self, house_info: str) -> Dict[str, Any]:
        """解析二手房基本信息"""
        import re
        parsed = {}
        parts = house_info.split('|')
        parts = [p.strip() for p in parts if p.strip()]
        
        # 常见格式: 3室2厅 | 89.12平米 | 南 | 精装
        if len(parts) >= 1:
            parsed['room_type'] = parts[0]
        if len(parts) >= 2:
            # 解析面积
            area_match = re.search(r'([\d.]+)', parts[1])
            if area_match:
                parsed['square'] = float(area_match.group(1))
        if len(parts) >= 3:
            parsed['direction'] = parts[2]
        if len(parts) >= 4:
            parsed['decoration'] = parts[3]
        
        return parsed
    
    def _parse_total_price_ershou(self, price_text: str) -> Optional[float]:
        """解析二手房总价"""
        import re
        match = re.search(r'(\d+\.?\d*)', price_text)
        if match:
            return float(match.group(1))
        return None
    
    def _parse_unit_price(self, price_text: str) -> Optional[int]:
        """解析单价"""
        import re
        match = re.search(r'(\d+)', price_text)
        if match:
            return int(match.group(1))
        return None
    
    def _parse_community_detail(self, soup: BeautifulSoup, result: Dict[str, Any]) -> Dict[str, Any]:
        """解析小区详情页"""
        try:
            # 均价
            price_elem = soup.select_one('.xiaoquPrice .price')
            if price_elem:
                price_text = price_elem.get_text(strip=True)
                import re
                match = re.search(r'(\d+)', price_text)
                if match:
                    result['avg_price'] = int(match.group(1))
            
            # 建筑年代
            info_items = soup.select('.xiaoquInfoItem')
            for item in info_items:
                label_elem = item.select_one('.xiaoquInfoLabel')
                value_elem = item.select_one('.xiaoquInfoContent')
                if label_elem and value_elem:
                    label = label_elem.get_text(strip=True)
                    value = value_elem.get_text(strip=True)
                    result[label] = value
            
            # 经纬度
            map_elem = soup.select_one('#map')
            if map_elem:
                # 从数据属性提取坐标
                lat = map_elem.get('data-latitude')
                lng = map_elem.get('data-longitude')
                result['latitude'] = lat
                result['longitude'] = lng
                
        except Exception as e:
            self.logger.warning(f"解析小区详情失败: {e}")
        
        return result
