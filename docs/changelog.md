# 更新日志

## v0.1.2 (2026-08-10)

### 优化
- **断点多任务隔离**：`checkpoint.py` 新增 `task_id` 参数，不同参数组合的搜索可各自独立断点续传，互不干扰
- **贝壳找房 multi-task 支持**：`beike.py` 传播 `task_id` 到断点方法，搜索时使用 task_id 隔离

### 变更
- 版本号更新至 v0.1.2

## v0.1.1 (2026-08-08)

### 优化
- **断点机制改为不限日期**：新增 `apt/checkpoint.py`，CheckpointManager 持久化断点，粒度到街道+页码，不限日期恢复
- **JSON 数据库迁移至 SQLite**：新增 `apt/database.py`，DatabaseManager 使用 WAL 模式 + 事务原子性写入，意外中断不损坏数据
- **模拟人类行为可配置**：`config.yaml` 新增 `browser.simulate_human_behavior` 开关，控制逐步滚动、随机延迟等行为
- **验证码超时可配置**：`config.yaml` 新增 `browser.captcha_timeout`，默认 600 秒（10 分钟）

### 变更
- CLI 重命名：`apt-findhome` → `findhome`（Python 包名 `apt-findhome` 不变）

### 文档
- README 新增设计初衷说明（半自动化折中方案）
- README 新增合规与使用风险提示（含判例参考）
- 更新配置指南，新增 browser 配置项说明

## v0.1.0 (2026-08-06)

### 初始版本
- 全新的模块化架构设计
- 项目命名：APT-FindHome
- 许可证：MIT
- 新增 LICENSE 文件（MIT）
- 全部 18 个 Python 文件头部为 MIT 标准格式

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