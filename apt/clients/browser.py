# Copyright (c) 2026 ElectriCat
# SPDX-License-Identifier: MIT

"""APT Selenium Chrome 浏览器客户端模块。

提供 ChromeDriver 类，封装 Selenium Chrome 浏览器的启动、导航、页面操作、
CAPTCHA 检测与手动处理等常用功能。
"""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Callable, Optional

from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException, WebDriverException

from .base import FilePathConfig

logger = logging.getLogger(__name__)


class ChromeDriver(FilePathConfig):
    """Selenium Chrome 浏览器驱动。

    封装 Chrome 浏览器的启动、导航、页面操作及 CAPTCHA 处理功能。
    继承自 FilePathConfig，统一管理文件路径与 IO 操作。

    Attributes:
        driver:                 Selenium WebDriver 实例。
        base_url:               基础 URL。
        options:                Chrome 选项配置。
        binary_location:        Chrome 可执行文件路径。
        proxy:                  代理地址。
        headless:               是否启用无头模式。
        simulate_human_behavior: 是否启用模拟人类行为。
        scroll_step:            是否启用手动逐步滚动。
        timeout:                默认等待超时时间（秒）。
        extra_wait:             页面加载后是否额外等待。
        to_CAPTCHA:             是否启用 CAPTCHA 检测。
        CAPTCHA_urls:           CAPTCHA 检测 URL 白名单列表。
        CAPTCHA_findlist:       CAPTCHA 元素定位条件列表，每项为 (By策略, 定位值)。
        CAPTCHA_max_time:       CAPTCHA 手动处理最大等待时间（秒）。
        CAPTCHA_check_interval: CAPTCHA 检测轮询间隔（秒）。
    """

    def __init__(
        self,
        root_dir: str | Path,
        base_url: str,
        database_name: str,
        log_level: str = "INFO",
        binary_location: Optional[str] = None,
        proxy: Optional[str] = None,
        headless: bool = False,
        simulate_human_behavior: bool = True,
        captcha_timeout: int = 600,
        scroll_step: bool = True,
        to_CAPTCHA: bool = False,
        CAPTCHA_urls: Optional[list[str]] = None,
        CAPTCHA_findlist: Optional[list[tuple[str, str]]] = None,
        timeout: int = 10,
        extra_wait: bool = True,
        CAPTCHA_max_time: int = 3600,
        CAPTCHA_check_interval: float = 1.0,
    ) -> None:
        """初始化 ChromeDriver。

        Args:
            root_dir:               项目根目录路径。
            base_url:               基础 URL。
            database_name:          数据库文件名。
            log_level:              日志级别，默认 "INFO"。
            binary_location:        Chrome 可执行文件路径，为 None 时从 .env 读取。
            proxy:                  代理地址，如 "http://127.0.0.1:8080"。
            headless:               是否启用无头模式。
            simulate_human_behavior: 是否启用模拟人类行为（逐步滚动、随机延迟等）。
            captcha_timeout:        验证码手动处理最大等待时间（秒），默认 600（10 分钟）。
            scroll_step:            是否启用手动逐步滚动（已弃用，请使用 simulate_human_behavior）。
            to_CAPTCHA:             是否启用 CAPTCHA 检测。
            CAPTCHA_urls:           CAPTCHA 检测 URL 白名单列表。
            CAPTCHA_findlist:       CAPTCHA 元素定位条件列表，每项为 (By策略, 定位值)。
            timeout:                默认等待超时时间（秒）。
            extra_wait:             页面加载后是否额外等待。
            CAPTCHA_max_time:       CAPTCHA 手动处理最大等待时间（秒，已弃用，请使用 captcha_timeout）。
            CAPTCHA_check_interval: CAPTCHA 检测轮询间隔（秒）。
        """
        # 调用父类初始化，统一管理文件路径与 IO
        super().__init__(
            root_dir=root_dir,
            log_level=log_level,
            database_name=database_name,
            has_config_dir=True,
            has_json_dir=True,
            has_html_dir=True,
            has_webp_dir=True,
            has_excel_dir=True,
        )

        self.base_url = base_url
        self.timeout = timeout
        self.extra_wait = extra_wait
        self.simulate_human_behavior = simulate_human_behavior
        self.scroll_step = scroll_step if not simulate_human_behavior else True
        self.headless = headless
        self.proxy = proxy
        self.to_CAPTCHA = to_CAPTCHA
        self.CAPTCHA_urls = CAPTCHA_urls or []
        self.CAPTCHA_findlist = CAPTCHA_findlist or []
        self.CAPTCHA_max_time = captcha_timeout
        self.CAPTCHA_check_interval = CAPTCHA_check_interval

        # 浏览器二进制路径：优先使用参数，否则从 .env 读取
        self.binary_location: str = ""
        if binary_location is not None:
            self.binary_location = binary_location
        else:
            self.binary_location = self._get_env("CHROME_BINARY_LOCATION", "")

        # 浏览器实例与选项（由 start() 初始化）
        self.driver: Optional[webdriver.Chrome] = None
        self.options: Optional[Options] = None

    # ------------------------------------------------------------------
    # 浏览器生命周期
    # ------------------------------------------------------------------

    def _setup_options(self) -> None:
        """配置 Chrome 浏览器选项。

        设置自动化检测禁用标志、二进制路径、代理、无头模式等参数。
        """
        self.options = Options()

        # 禁用自动化检测标志
        self.options.add_argument("--disable-blink-features=AutomationControlled")
        self.options.add_experimental_option("excludeSwitches", ["enable-automation"])
        self.options.add_experimental_option("useAutomationExtension", False)

        # 设置 Chrome 二进制路径
        if self.binary_location:
            self.options.binary_location = self.binary_location

        # 设置代理
        if self.proxy:
            self.options.add_argument(f"--proxy-server={self.proxy}")

        # 设置无头模式
        if self.headless:
            self.options.add_argument("--headless=new")

        # 通用优化参数
        self.options.add_argument("--no-sandbox")
        self.options.add_argument("--disable-dev-shm-usage")
        self.options.add_argument("--disable-gpu")
        self.options.add_argument("--window-size=1920,1080")
        self.options.add_argument("--lang=zh-CN")

        logger.info("Chrome 选项已配置（headless=%s, proxy=%s）", self.headless, self.proxy)

    def _init_driver(self) -> None:
        """初始化 Selenium WebDriver 实例。"""
        if self.options is None:
            raise RuntimeError("请先调用 _setup_options() 配置 Chrome 选项")

        try:
            self.driver = webdriver.Chrome(options=self.options)
            logger.info("Chrome WebDriver 初始化成功")
        except WebDriverException as e:
            logger.error("Chrome WebDriver 初始化失败: %s", e)
            raise

    def start(self) -> None:
        """启动浏览器。

        依次执行：配置选项 → 初始化驱动。
        """
        logger.info("正在启动 Chrome 浏览器...")
        self._setup_options()
        self._init_driver()
        logger.info("Chrome 浏览器启动完成")

    def close(self) -> None:
        """关闭浏览器并释放资源。"""
        if self.driver is not None:
            try:
                self.driver.quit()
                logger.info("Chrome 浏览器已关闭")
            except WebDriverException as e:
                logger.warning("关闭浏览器时出现异常: %s", e)
            finally:
                self.driver = None
        else:
            logger.debug("浏览器未启动，无需关闭")

    def restart(self) -> None:
        """重启浏览器。

        依次执行：关闭旧实例 → 启动新实例。
        """
        logger.info("正在重启 Chrome 浏览器...")
        self.close()
        self.start()
        logger.info("Chrome 浏览器重启完成")

    # ------------------------------------------------------------------
    # 页面导航
    # ------------------------------------------------------------------

    def navigate(self, url: str) -> None:
        """导航到指定 URL。

        Args:
            url: 目标页面 URL。

        Raises:
            RuntimeError: 浏览器未启动时抛出。
            WebDriverException: 导航失败时抛出。
        """
        if self.driver is None:
            raise RuntimeError("浏览器未启动，请先调用 start()")
        logger.info("正在导航到: %s", url)
        try:
            self.driver.get(url)
            if self.extra_wait:
                time.sleep(1)
            logger.info("页面加载完成: %s", url)
        except WebDriverException as e:
            logger.error("导航失败 %s: %s", url, e)
            raise

    # ------------------------------------------------------------------
    # 元素等待
    # ------------------------------------------------------------------

    def wait_for_element(
        self,
        by: str,
        value: str,
        timeout: Optional[int] = None,
    ) -> WebElement:
        """等待页面元素出现并返回该元素。

        Args:
            by:      定位策略（如 By.ID, By.CLASS_NAME, By.CSS_SELECTOR）。
            value:   定位值。
            timeout: 超时时间（秒），为 None 则使用实例的 timeout 属性。

        Returns:
            定位到的 WebElement 对象。

        Raises:
            RuntimeError:    浏览器未启动时抛出。
            TimeoutException: 超时未找到元素时抛出。
        """
        if self.driver is None:
            raise RuntimeError("浏览器未启动，请先调用 start()")

        wait = WebDriverWait(self.driver, timeout or self.timeout)
        element = wait.until(EC.presence_of_element_located((by, value)))
        return element

    # ------------------------------------------------------------------
    # 页面滚动
    # ------------------------------------------------------------------

    def scroll_to_bottom(self, step: int = 500, delay: float = 0.5) -> None:
        """模拟手动滚动，逐步将页面滚动到底部。

        适用于动态加载的页面，通过逐步滚动触发懒加载内容。
        若 scroll_step 为 False，则直接一次性滚动到底部。

        Args:
            step:  每次滚动的像素距离（默认 500）。
            delay: 每次滚动后的等待时间（秒，默认 0.5）。

        Raises:
            RuntimeError: 浏览器未启动时抛出。
        """
        if self.driver is None:
            raise RuntimeError("浏览器未启动，请先调用 start()")

        if not self.scroll_step:
            # 直接一次性滚动到底部
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(delay)
            logger.info("页面已滚动到底部（一次性）")
            return

        # 逐步滚动
        current_height = 0
        scroll_height = self.driver.execute_script("return document.body.scrollHeight")
        while current_height < scroll_height:
            current_height += step
            self.driver.execute_script(f"window.scrollTo(0, {current_height});")
            time.sleep(delay)
            scroll_height = self.driver.execute_script("return document.body.scrollHeight")
        logger.info("页面已滚动到底部（逐步，步长=%d）", step)

    # ------------------------------------------------------------------
    # 页面内容获取
    # ------------------------------------------------------------------

    def get_page_source(self) -> str:
        """获取当前页面的 HTML 源代码。

        Returns:
            页面 HTML 字符串。浏览器未启动时返回空字符串。
        """
        if self.driver is None:
            logger.warning("浏览器未启动，无法获取页面源代码")
            return ""
        return self.driver.page_source

    def get_soup(self) -> BeautifulSoup:
        """将当前页面源代码解析为 BeautifulSoup 对象。

        Returns:
            BeautifulSoup 解析对象。浏览器未启动或页面为空时返回空 soup。
        """
        html = self.get_page_source()
        if not html:
            return BeautifulSoup("", "html.parser")
        return BeautifulSoup(html, "html.parser")

    # ------------------------------------------------------------------
    # CAPTCHA 处理
    # ------------------------------------------------------------------

    def check_captcha(self, findlist: list[tuple[str, str]]) -> bool:
        """检查页面中是否存在 CAPTCHA 验证元素。

        Args:
            findlist: CAPTCHA 元素定位条件列表，每项为 (By策略, 定位值)。

        Returns:
            检测到 CAPTCHA 返回 True，否则返回 False。
        """
        if self.driver is None:
            return False

        for by, value in findlist:
            try:
                elements = self.driver.find_elements(by, value)
                if elements:
                    logger.info("检测到 CAPTCHA 元素: (%s, %s)", by, value)
                    return True
            except WebDriverException:
                continue
        return False

    def wait_for_captcha(
        self,
        max_time: int = 3600,
        check_interval: float = 1.0,
    ) -> bool:
        """等待用户手动完成 CAPTCHA 验证。

        在指定时间内持续检测 CAPTCHA 是否已被解决。
        适用于需要人工介入的 CAPTCHA 验证场景。

        Args:
            max_time:       最大等待时间（秒，默认 3600）。
            check_interval: 检测间隔（秒，默认 1.0）。

        Returns:
            CAPTCHA 已解决（元素消失）返回 True，超时返回 False。
        """
        if not self.CAPTCHA_findlist:
            logger.warning("CAPTCHA_findlist 为空，无法检测 CAPTCHA 状态，默认跳过")
            return True

        logger.info("等待 CAPTCHA 手动解决（最长 %d 秒）...", max_time)
        start_time = time.time()
        while time.time() - start_time < max_time:
            if not self.check_captcha(self.CAPTCHA_findlist):
                logger.info("CAPTCHA 验证已通过")
                return True
            time.sleep(check_interval)

        logger.warning("CAPTCHA 等待超时（%d 秒）", max_time)
        return False

    def captcha_handler(
        self,
        on_captcha: Optional[Callable[[], None]] = None,
        on_solved: Optional[Callable[[], None]] = None,
    ) -> Optional[bool]:
        """CAPTCHA 综合处理流程。

        检测当前页面是否触发 CAPTCHA，若触发则调用回调并等待手动解决。
        支持自定义 on_captcha（触发时回调）和 on_solved（解决后回调）。

        Args:
            on_captcha: CAPTCHA 触发时的回调函数（如通知用户）。
            on_solved:  CAPTCHA 解决后的回调函数（如继续操作）。

        Returns:
            CAPTCHA 已解决返回 True，
            未触发 CAPTCHA 或未启用检测返回 None，
            超时未解决返回 False。
        """
        if not self.to_CAPTCHA:
            return None

        # 检查当前 URL 是否在 CAPTCHA 白名单中
        if self.CAPTCHA_urls and self.driver is not None:
            current_url = self.driver.current_url
            if not any(captcha_url in current_url for captcha_url in self.CAPTCHA_urls):
                return None

        # 检测 CAPTCHA 元素是否存在
        if not self.CAPTCHA_findlist or not self.check_captcha(self.CAPTCHA_findlist):
            return None

        logger.info("CAPTCHA 触发，等待手动解决...")
        if on_captcha is not None:
            on_captcha()

        result = self.wait_for_captcha(
            max_time=self.CAPTCHA_max_time,
            check_interval=self.CAPTCHA_check_interval,
        )

        if result and on_solved is not None:
            on_solved()

        return result