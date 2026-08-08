# 使用示例

## 基础用法

### 导入模块

```python
from apt import APT, BaiduMapAPI, BeiKeLouPan, BeiKeErShouFang
```

### 配置百度地图 API

```python
from apt.clients.baidu import BaiduMapAPI

baidu = BaiduMapAPI(root_dir="./data")
result = baidu.RegionSearch(
    query="房地产",
    region="浙江省杭州市临平区"
)
print(result)
```

### 搜索贝壳新房

```python
from apt.clients.beike import BeiKeLouPan

beike = BeiKeLouPan(root_dir="./data")
df = beike.search(
    street_limit=["临平新城", "东湖"],
    price_limit=[0, 30000],
    sale_status_limit=["在售", "待售"]
)
print(df.head())
```

### 搜索贝壳二手房

```python
from apt.clients.beike import BeiKeErShouFang

ershou = BeiKeErShouFang(root_dir="./data")
df = ershou.search(
    street_limit=["临平新城", "东湖"],
    price_limit=[0, 300],
    room_limit=[2, 3, 4]
)
print(df.head())
```

## 完整流水线

### 获取区域房屋信息并计算地理关系

```python
from apt import APT

apt = APT(root_dir="./data")

# 第一步：获取房屋信息
house_info = {}  # 从 BeiKe 获取

# 第二步：整合 POI 信息
result = apt.GetReginAPTInfo(
    house_info_dict=house_info,
    house_info_dfs=df,
    center="时代悦章府",
    tag="房地产"
)

# 第三步：导出到 Excel
apt.ExportToExcel(result, output_path="./output/分析报告.xlsx")
```

### 使用 YAML 配置

```yaml
# config.yaml
paths:
  root_dir: "./data"
  output_dir: "./output"
baidu_map:
  timeout: 30
  wait_time: 1.0
search:
  default_radius: 5000
  poi_types:
    - "房地产"
    - "购物"
```

```python
from apt import APT
from apt.config import load_config

config = load_config("config.yaml")
apt = APT(root_dir="./data", config=config)
apt.run()
```

### 使用 CLI

```bash
# 运行完整流水线
findhome run --root-dir ./data --config config.yaml

# POI 搜索
findhome search --query "房地产" --region "浙江省杭州市临平区"

# 导出 Excel
findhome export --mode MV --data-dir ./data --output-dir ./output
```