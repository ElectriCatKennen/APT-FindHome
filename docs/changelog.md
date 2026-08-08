# 更新日志

## v0.1.0 (2026-08-06)

### 初始版本
- 全新的模块化架构设计
- 项目命名：APT-FindHome
- 许可证：BUSL-1.1（非商业使用免费，商业使用需联系作者授权）
- 新增 LICENSE 文件（BUSL-1.1 完整文本）
- 全部 16 个 Python 文件头部为 BUSL-1.1 标准格式

### 客户端
- `apt/clients/baidu.py`：百度地图 API 封装（POI 检索、路线规划、地理编码、天气查询）
- `apt/clients/browser.py`：Selenium ChromeDriver 浏览器驱动（含 CAPTCHA 处理）
- `apt/clients/beike.py`：贝壳找房数据爬取（新房 + 二手房）
- `apt/clients/fangtianxia.py`：房天下租房数据爬取（❌ 已废弃，代码保留仅供参考）

### 流水线
- `apt/pipeline/mainflow.py`：APT 主协调类，整合搜索 → 分类 → POI 检索 → 地理计算 → 导出
- `apt/pipeline/search.py`：搜索流水线函数
- `apt/pipeline/export.py`：数据导出函数（Excel / JSON / 报告）

### 基础设施
- `apt/config.py`：YAML 配置管理，支持默认值 → 配置文件 → 运行时参数三级覆盖
- `apt/utils.py`：工具函数
- `apt/patterns.py`：常量与模式定义
- 文档体系：README / CHANGELOG / API 参考 / 配置指南 / FAQ / 示例
- ChromeDriver 配置指引完善（Chrome for Testing 下载链接）
- `.gitignore` 排除敏感数据目录

### 依赖
- `pandas`, `openpyxl`, `xlwings`, `requests`, `beautifulsoup4`, `selenium`, `pillow`, `tqdm`, `pyyaml`, `python-dotenv`