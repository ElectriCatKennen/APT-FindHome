# APT-FindHome - 房屋信息与 POI 地理信息整合分析工具

> **版本**: v0.1.0 | **许可证**: MIT

APT-FindHome 是一个半自动化的房屋信息与 POI 地理信息整合分析工具。它通过百度地图 API 和 Selenium 浏览器爬虫，从贝壳找房等平台采集数据，结合 POI 检索、地理关系计算、数据导出等功能，辅助购房决策。

> ⚠️ **半自动化说明**：Web 爬虫部分采用**人工介入验证码**模式。遇到图形验证码时，程序会自动检测并等待最多 10 分钟，等待用户手动输入验证码后继续运行。并非全自动无人值守。
>
> **设计初衷**：这是一条介于"纯手动浏览"与"全自动爬虫"之间的折中路线。全自动爬虫容易触发反爬机制导致账号/IP 被封，纯手动浏览又效率低下。APT-FindHome 通过半自动化 + 人工验证码介入 + 模拟人类行为，在采集效率与账号安全之间取得平衡。

## 功能特性

### 数据采集（半自动）

- **贝壳找房数据**：新房 + 二手房信息检索与筛选
- **人工验证码处理**：自动检测图形验证码，等待人工输入（默认 10 分钟超时）
- **断点续存**：不限日期的断点机制，程序中断后重启可从上次位置继续爬取（以街道+页码为粒度）
- **SQLite 数据库**：WAL 模式 + 事务原子性写入，意外中断不损坏数据（兼容 JSON 导出）
- **模拟人类行为**（可选）：随机上下滚动页面、自然移动到翻页按钮后点击，降低被反爬虫机制识别的概率
- **百度地图 API 集成**：POI 检索（区域/圆形/详情）、驾车路线规划、地理编码、天气查询

### 数据分析

- **地理关系计算**：小区到指定中心的距离、方位角、方位描述
- **数据导出**：Excel / JSON / 完整报告

### 配置与使用

- **YAML 配置管理**：三级优先级（默认值 → 配置文件 → 运行时参数）
- **CLI 支持**：`findhome run` / `findhome search` / `findhome export`

## 快速开始

### 安装

```bash
pip install -e .
```

### 配置

1. 在 [百度地图开放平台](https://lbsyun.baidu.com/) 获取 AK 和 SK
2. 在项目根目录创建 `.env` 文件：
```ini
BAIDU_MAP_AK="your_ak_here"
BAIDU_MAP_SK="your_sk_here"
CHROME_BINARY_LOCATION="C:/Program Files/Google/Chrome/Application/chrome.exe"
```

### ChromeDriver 配置

APT 使用 Selenium 驱动 Chrome 浏览器进行数据爬取，需要自行安装 ChromeDriver：

1. 确保已安装 Chrome 浏览器（版本 >= 100）
2. 打开 `chrome://version/` 查看浏览器版本号
3. 访问 [Chrome for Testing](https://googlechromelabs.github.io/chrome-for-testing/) 下载对应版本的 ChromeDriver
4. 解压后，在 `.env` 中配置 `CHROME_BINARY_LOCATION` 指向 `chrome.exe` 的路径

> 提示：不同版本的 Chrome 需要对应版本的 ChromeDriver，请务必匹配版本号。

### 使用

```python
from apt import APT

apt = APT(root_dir="./data")
result = apt.run(
    center="时代悦章府",
    tag="房地产"
)
```

## 项目结构

```
apt/
├── __init__.py          # 包入口
├── __main__.py          # CLI 入口
├── config.py            # YAML 配置管理
├── checkpoint.py        # 断点管理器（不限日期恢复）
├── database.py          # SQLite 数据库管理器（事务安全）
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

## 文档

- [更新日志](docs/changelog.md)
- [API 参考](docs/api-reference/index.md)
- [配置指南](docs/user-guide/configuration.md)
- [常见问题](docs/faq.md)
- [使用示例](docs/examples/index.md)

## 合规与使用风险提示

本工具仅供**个人学习研究**使用，**不提供商业数据采集服务**。使用前请仔细阅读目标网站的《用户协议》和 `robots.txt`，确认是否允许自动化浏览行为。

- **非破解措施**：本工具使用真实浏览器 + 人工验证码介入，**不自动破解**任何技术防护措施（加密算法、签名校验、设备指纹等），不修改数据来源标识
- **请求频率控制**：使用者应合理控制请求频率（默认 1 秒间隔），避免对目标服务器造成负担
- **不二次分发**：本工具获取的数据仅供本地分析使用，不得去除水印或向第三方传播
- **法律风险自担**：因使用本工具产生的任何法律风险由使用者自行承担，作者不对任何误用行为负责
- **侵权删除**：如有侵权内容，请联系作者删除

**参考判例**：
- 贝壳诉推推99案（2022）：批量抓取房源数据+去除水印+二次分发，判赔 550 万元（不正当竞争）
- 得物APP爬虫案（2024）：破解API加密算法+批量获取设备指纹，判提供侵入计算机信息系统程序罪（有期徒刑 3 年缓刑 3 年）

本项目的设计和上述判例的关键区别在于：**不破解技术防护措施、不去除水印、不二次分发、不商用**。

## 许可证

MIT License。详见 [LICENSE](LICENSE) 文件。