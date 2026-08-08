# 常见问题

## 安装与配置

### Q: 如何安装依赖？
```bash
pip install -r requirements.txt
# 或使用 pip install .
```

### Q: 如何配置百度地图 API？
1. 在 [百度地图开放平台](https://lbsyun.baidu.com/) 注册并创建应用
2. 获取 AK（访问密钥）和 SK（签名密钥）
3. 在项目根目录创建 `.env` 文件：
```
BAIDU_MAP_AK="your_ak_here"
BAIDU_MAP_SK="your_sk_here"
```

### Q: 需要安装 Chrome 浏览器和 ChromeDriver 吗？
是的，APT 使用 Selenium 驱动 Chrome 浏览器进行数据爬取。

**配置步骤：**
1. 确保已安装 Chrome 浏览器（版本 >= 100）
2. 打开 `chrome://version/` 查看浏览器版本号
3. 访问 [Chrome for Testing](https://googlechromelabs.github.io/chrome-for-testing/) 下载对应版本的 ChromeDriver
4. 解压后，在 `.env` 中配置路径：
```
CHROME_BINARY_LOCATION="driver/chrome-win64/chrome.exe"
```

> 注意：不同版本的 Chrome 需要对应版本的 ChromeDriver，请务必匹配版本号。
> 如果版本不匹配，Selenium 启动时会报错 `session not created`。

## 使用

### Q: 如何运行完整流水线？
```python
from apt import APT

apt = APT(root_dir="./data")
result = apt.run(
    center="时代悦章府",
    tag="房地产",
    output_mode="excel"
)
```

### Q: 如何只搜索百度地图 POI？
```python
from apt.clients.baidu import BaiduMapAPI

baidu = BaiduMapAPI(root_dir="./data")
result = baidu.RegionSearch(
    query="房地产",
    region="浙江省杭州市临平区"
)
```

### Q: 如何导出数据到 Excel？
```python
from apt.pipeline.export import export_to_excel

export_to_excel(df, "./output/result.xlsx", sheet_name="分析结果")
```

## 数据

### Q: 数据存储在哪里？
默认在项目根目录下：
- `config/`：数据库 JSON 文件
- `json/`：原始 JSON 数据
- `html/`：抓取的 HTML 页面
- `excel/`：导出的 Excel 文件
- `webp/`：图片文件

### Q: 如何管理数据库？
APT 自动管理 JSON 数据库文件，每次搜索后更新。可以通过 `FilePathConfig.ReadDatabase()` 和 `WriteDatabase()` 手动读写。

## 常见错误

### Q: 报错 `ModuleNotFoundError: No module named 'apt'`
确保在项目根目录运行，或使用 `pip install -e .` 安装开发模式。

### Q: Chrome 浏览器无法启动
检查 `.env` 中的 `CHROME_BINARY_LOCATION` 路径是否正确，Chrome 版本是否 >= 100。

### Q: 百度地图 API 返回 `401` 错误
检查 AK 和 SK 是否正确，是否在百度地图开放平台启用了对应 API 服务。