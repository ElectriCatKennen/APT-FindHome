# 配置指南

APT 支持 YAML 格式的配置文件，通过 APT 主类或 CLI 的 `--config` 参数加载。

## 配置优先级

1. **默认值**：代码内置的 `DEFAULT_CONFIG`
2. **配置文件**：YAML 文件覆盖默认值
3. **运行时参数**：API 调用时传参覆盖配置文件

## 配置模板

```yaml
paths:
  root_dir: "."                    # 项目根目录
  output_dir: null                 # 输出目录（null=与root_dir相同）
  config_dir: config               # 配置文件目录
  data_dir: data                   # 数据目录

baidu_map:
  ak_env: "BAIDU_MAP_AK"          # .env 中 AK 的环境变量名
  sk_env: "BAIDU_MAP_SK"          # .env 中 SK 的环境变量名
  host: "https://api.map.baidu.com"
  timeout: 30                      # 请求超时（秒）
  wait_time: 1.0                   # 请求间隔（秒）

browser:
  chrome_binary_env: "CHROME_BINARY_LOCATION"  # Chrome 路径的环境变量名
  headless: false                  # 无头模式
  simulate_human_behavior: true    # 模拟人类行为（逐步滚动、随机延迟等）
  captcha_timeout: 600             # 验证码等待超时（秒，默认 10 分钟）
  timeout: 10                      # 页面加载超时（秒）

search:
  poi_types:                       # 默认 POI 检索类型
    - "房地产"
    - "购物"
    - "生活服务"
    - "教育培训"
    - "医疗"
    - "交通设施"
    - "出入口"
  default_radius: 3000             # 默认检索半径（米）
  default_scope: 2                 # 搜索范围（1=基本信息, 2=详细信息）

export:
  output_mode: "MV"                # 导出模式（M=按模型, V=按版本, A=按答案）
  addname: ""                      # 导出文件名后缀

beike:
  base_url: "https://hz.fang.ke.com/loupan/"
  sale_status_limit:
    - "待售"
    - "在售"
  house_type_limit:
    - "住宅"
  price_limit: [0, 40000]          # 单价上限（元/㎡）
  street_limit: []                 # 街道限制（空=全部）
```

## 环境变量配置

敏感信息（API 密钥、Chrome 路径）通过 `.env` 文件配置，不提交到 Git：

```ini
# .env 文件（放在项目根目录）
BAIDU_MAP_AK="your_baidu_map_ak"
BAIDU_MAP_SK="your_baidu_map_sk"
CHROME_BINARY_LOCATION="driver/chrome-win64/chrome.exe"
```

## 使用示例

```python
from apt.config import load_config

# 加载默认配置
config = load_config()

# 加载配置文件 + 覆盖部分参数
config = load_config(
    "config.yaml",
    overrides={"paths": {"output_dir": "./output"}}
)

# 通过 APT 主类传入
from apt import APT
apt = APT(root_dir="./data", config=config)
```