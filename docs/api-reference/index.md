# API 参考文档

## 包结构

```
apt/
├── __init__.py          # 包入口，导出公开 API
├── __main__.py          # CLI 入口
├── config.py            # YAML 配置管理
├── clients/
│   ├── base.py          # FilePathConfig 基类
│   ├── baidu.py         # 百度地图 API
│   ├── browser.py       # Selenium ChromeDriver
│   └── beike.py         # 贝壳找房
├── pipeline/
│   ├── mainflow.py      # APT 主协调类
│   ├── search.py        # 搜索流水线
│   └── export.py        # 导出流水线
├── utils.py             # 工具函数
└── patterns.py          # 常量与模式
```

## 配置管理

### `AptConfig`

```python
class AptConfig:
    def __init__(self, config_path: Optional[str] = None, overrides: Optional[dict] = None)
```

YAML 配置管理器，三级优先级：默认值 → 配置文件 → 运行时覆盖。

**属性：**

| 属性 | 类型 | 说明 |
|------|------|------|
| `paths` | dict | 路径配置（root_dir, output_dir, config_dir, data_dir） |
| `baidu_map` | dict | 百度地图 API 配置（ak_env, sk_env, host, timeout, wait_time） |
| `browser` | dict | 浏览器配置（chrome_binary_env, headless, timeout） |
| `search` | dict | 搜索配置（poi_types, default_radius, default_scope） |
| `export` | dict | 导出配置（output_mode, addname） |
| `beike` | dict | 贝壳配置（base_url, sale_status_limit, price_limit 等） |
### `load_config`

```python
def load_config(config_path: str, overrides: Optional[dict] = None) -> AptConfig
```

便捷加载函数。

## 数据源客户端

### `FilePathConfig`

```python
class FilePathConfig:
    def __init__(self, root_dir, log_level='INFO', has_env=True, has_config_dir=True, 
                 database_name=None, has_json_dir=True, has_html_dir=True, 
                 has_webp_dir=True, has_excel_dir=True)
```

文件路径配置基类，管理目录创建、JSON/Excel/HTML/WEBP 文件读写。

**方法：**
- `ReadDotEnv(dotenv_path=None) -> dict` — 读取 `.env` 文件
- `ReadJSON(filepath) -> dict` — 读取 JSON 文件
- `WriteJSON(filepath, data) -> None` — 写入 JSON 文件
- `ReadDatabase() -> dict` — 读取数据库 JSON
- `WriteDatabase() -> None` — 写入数据库 JSON
- `ReadExcel(filepath, sheet_name=0) -> pd.DataFrame` — 读取 Excel
- `WriteExcel(df, filepath, sheet_name='Sheet1') -> None` — 写入 Excel
- `SaveToExcel(df, filename, mode='w', sheet_name='Sheet1') -> None` — 保存到 excel 目录
- `ReadHtml(filepath) -> BeautifulSoup` — 读取 HTML 文件
- `SaveHtml(content, filename) -> None` — 保存 HTML 到 html 目录
- `ReadWebp(filepath) -> Image` — 读取 WEBP 图片
- `SaveWebp(content, filename) -> None` — 保存 WEBP 到 webp 目录

### `WebAPIConfig`

```python
class WebAPIConfig(FilePathConfig):
    def __init__(self, host, ak_envname, sk_envname, root_dir, log_level='WARNING', 
                 database_name='WebAPIDemo', timeout=30.0, wait_time=1.0, ...)
```

Web API 配置基类，从 `.env` 读取 AK/SK，支持签名鉴权。

### `BaiduMapAPI`

```python
class BaiduMapAPI(WebAPIConfig):
    def __init__(self, root_dir, ak_envname='BAIDU_MAP_AK', sk_envname='BAIDU_MAP_SK', 
                 host='https://api.map.baidu.com', ...)
```

百度地图 API 封装。

**主要方法：**

| 方法 | 说明 |
|------|------|
| `PlaceSearch(query, region, tag, ...)` | POI 综合搜索 |
| `RegionSearch(query, region, tag, ...)` | 行政区划区域检索 |
| `LocationSearch(query, location, radius, tag, ...)` | 圆形区域检索 |
| `UidSearch(uid, ...)` | 地点详情检索 |
| `DirectionDriving(origin, destination, ...)` | 驾车路线规划 |
| `DirectionLite(origin, destination, ...)` | 轻量级路线规划 |
| `Distance(origin, destination, ...)` | 距离测量 |
| `Geocode(address, ...)` | 地理编码 |
| `ReverseGeocode(location, ...)` | 逆地理编码 |
| `IPLocation(ip, ...)` | IP 定位 |
| `Weather(district_id, ...)` | 天气查询 |
| `CalcBearing(lat1, lon1, lat2, lon2)` | 计算方位角 |
| `CalcDistance(lat1, lon1, lat2, lon2)` | 计算距离 |

### `ChromeDriver`

```python
class ChromeDriver(FilePathConfig):
    def __init__(self, root_dir, base_url, database_name, ...)
```

Selenium Chrome 浏览器驱动。

**主要方法：**

| 方法 | 说明 |
|------|------|
| `start()` | 启动浏览器 |
| `close()` | 关闭浏览器 |
| `restart()` | 重启浏览器 |
| `navigate(url)` | 导航到 URL |
| `wait_for_element(by, value)` | 等待元素出现 |
| `scroll_to_bottom(step, delay)` | 滚动页面到底部 |
| `get_page_source()` | 获取页面 HTML |
| `get_soup()` | 获取 BeautifulSoup 对象 |
| `check_captcha(findlist)` | 检测 CAPTCHA |
| `wait_for_captcha(max_time, interval)` | 等待 CAPTCHA 解决 |
| `captcha_handler()` | CAPTCHA 处理流程 |

### `BeiKeLouPan`

```python
class BeiKeLouPan(ChromeDriver):
    def __init__(self, root_dir, base_url='https://hz.fang.ke.com/loupan/', ...)
```

贝壳新房信息检索。

**主要方法：**
- `search(street_limit, sale_status_limit, house_type_limit, price_limit, square_limit) -> pd.DataFrame`
- `parse_loupan_list(soup) -> list`
- `parse_loupan_detail(soup) -> dict`
- `save_to_database(df) -> None`

### `BeiKeErShouFang`

```python
class BeiKeErShouFang(BeiKeLouPan):
    def __init__(self, root_dir, base_url='https://hz.ke.com/ershoufang/', ...)
```

贝壳二手房信息检索。

**主要方法：**
- `search(street_limit, price_limit, square_limit, room_limit) -> pd.DataFrame`
- `parse_ershoufang_list(soup) -> list`
- `parse_ershoufang_detail(soup) -> dict`
- `search_community(community_name) -> dict`
- `save_community_db(data) -> None`

## 主协调类

### `APT`

```python
class APT:
    def __init__(self, root_dir, config=None)
```

房屋信息与 POI 信息整合分析主类。

**主要方法：**

| 方法 | 说明 |
|------|------|
| `GetReginAPTInfo(house_info_dict, house_info_dfs, center, tag)` | 获取区域房屋信息并计算地理关系 |
| `ClassifyHouseToAPT(house_info_dict)` | 按小区分类房屋信息 |
| `GetReginPOIInfo(apt_info_dict, tag)` | 获取小区 POI 信息 |
| `CalcGeoRelation(apt_info_dict, center)` | 计算地理关系 |
| `ExportToExcel(df, output_path, mode)` | 导出 Excel |
| `run(**kwargs)` | 完整流水线 |

## 搜索流水线

```python
def search_baidu_poi(query, region, location, radius, tag, baidu_api) -> dict
def search_beike_loupan(street_limit, price_limit, beike_client) -> pd.DataFrame
def search_beike_ershoufang(street_limit, price_limit, beike_client) -> pd.DataFrame
```

## 导出流水线

```python
def export_to_excel(df, output_path, sheet_name, mode) -> str
def export_to_json(data, output_path) -> str
def export_report(apt_result, output_dir, format) -> list
```