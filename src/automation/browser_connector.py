# -*- coding: utf-8 -*-
"""
浏览器连接器
负责管理浏览器连接、页面导航和元素交互
"""

import time
import random
import logging
from typing import Optional, List, Dict, Any, Union, Tuple
from pathlib import Path
from urllib.parse import urlparse

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import (
    TimeoutException, NoSuchElementException, 
    WebDriverException, ElementNotInteractableException
)
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.microsoft import EdgeChromiumDriverManager
from webdriver_manager.firefox import GeckoDriverManager

from ..core.exceptions import BrowserException, TimeoutException as QizhenTimeoutException
from ..core.config_manager import BrowserConfig
from ..core.logger_setup import log_performance


class BrowserConnector:
    """浏览器连接器类"""
    
    def __init__(self, config: BrowserConfig):
        self.config = config
        self.driver: Optional[webdriver.Remote] = None
        self.logger = logging.getLogger(__name__)
        self._connected = False
        self._current_url = ""
        self._page_title = ""
        
        # 浏览器驱动管理器映射
        self._driver_managers = {
            "chrome": ChromeDriverManager,
            "edge": EdgeChromiumDriverManager,
            "firefox": GeckoDriverManager
        }
        
        # 浏览器选项映射
        self._browser_options = {
            "chrome": webdriver.ChromeOptions,
            "edge": webdriver.EdgeOptions,
            "firefox": webdriver.FirefoxOptions
        }
    
    def connect(self, timeout: int = 30) -> bool:
        """
        连接浏览器
        
        Args:
            timeout: 连接超时时间
            
        Returns:
            bool: 连接是否成功
        """
        try:
            self.logger.info(f"正在连接 {self.config.type} 浏览器...")
            
            # 1. 创建浏览器选项
            options = self._create_browser_options()
            
            # 2. 获取驱动程序路径
            import os
            os.environ['WDM_SSL_VERIFY'] = '0'
            self.logger.debug(f"开始获取 {self.config.type} 驱动程序路径...")
            # 指定Chrome版本以确保与浏览器版本匹配
            if self.config.type == "chrome":
                driver_manager = self._driver_managers[self.config.type](driver_version="143.0.7499.148")
            else:
                driver_manager = self._driver_managers[self.config.type]()
            self.logger.debug("驱动管理器初始化完成")
            try:
                driver_path = driver_manager.install()
                self.logger.debug(f"驱动程序下载完成，路径: {driver_path}")
            except Exception as e:
                self.logger.error(f"驱动程序下载失败: {e}")
                raise
            self.logger.debug(f"驱动程序路径: {driver_path}")
            
            # 3. 创建浏览器实例
            from selenium.webdriver.chrome.service import Service as ChromeService
            from selenium.webdriver.edge.service import Service as EdgeService
            from selenium.webdriver.firefox.service import Service as FirefoxService

            # 尝试使用绝对路径创建浏览器实例
            if self.config.type == "chrome":
                service = ChromeService(driver_path)
                self.driver = webdriver.Chrome(
                    service=service,
                    options=options
                )
            elif self.config.type == "edge":
                service = EdgeService(driver_path)
                self.driver = webdriver.Edge(
                    service=service,
                    options=options
                )
            elif self.config.type == "firefox":
                # 对于Firefox，使用旧版初始化方式作为备选
                service = FirefoxService(driver_path)
                self.driver = webdriver.Firefox(
                    service=service,
                    options=options
                )
            else:
                raise BrowserException(f"不支持的浏览器类型: {self.config.type}")
            
            # 4. 设置浏览器窗口
            if self.config.window_size:
                self.driver.set_window_size(*self.config.window_size)
            
            # 5. 设置隐式等待
            self.driver.implicitly_wait(10)
            
            self._connected = True
            self.logger.info("浏览器连接成功")
            return True
            
        except Exception as e:
            self.logger.error(f"浏览器连接失败: {e}")
            self._connected = False
            return False
    
    def _create_browser_options(self) -> webdriver.ChromeOptions:
        """创建浏览器选项"""
        options = self._browser_options[self.config.type]()
        
        # 基本选项
        if self.config.headless:
            options.add_argument("--headless")
        
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--disable-extensions")
        options.add_argument("--disable-plugins")
        options.add_argument("--disable-images")
        options.add_argument("--ignore-certificate-errors")
        
        # 窗口大小
        if self.config.window_size:
            width, height = self.config.window_size
            options.add_argument(f"--window-size={width},{height}")
        
        # 用户数据目录
        if self.config.user_data_dir:
            user_data_dir = Path(self.config.user_data_dir).expanduser()
            user_data_dir.mkdir(parents=True, exist_ok=True)
            options.add_argument(f"--user-data-dir={user_data_dir}")
            
            if self.config.profile_name:
                options.add_argument(f"--profile-directory={self.config.profile_name}")
        
        # 远程调试
        if self.config.debug_port:
            options.add_argument(f"--remote-debugging-port={self.config.debug_port}")
        
        # 反检测选项
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        
        # 禁用WebRTC防止IP泄露
        options.add_argument("--disable-webrtc")
        options.add_argument("--force-webrtc-ip-handling-policy=default_public_interface_only")
        
        return options
    
    def disconnect(self):
        """断开浏览器连接"""
        try:
            if self.driver:
                self.driver.quit()
                self.driver = None
                self._connected = False
                self.logger.info("浏览器连接已断开")
        except Exception as e:
            self.logger.error(f"断开浏览器连接时出错: {e}")
    
    def navigate_to(self, url: str, timeout: int = 30) -> bool:
        """
        导航到指定URL
        
        Args:
            url: 目标URL
            timeout: 页面加载超时时间
            
        Returns:
            bool: 导航是否成功
        """
        try:
            self.logger.info(f"正在导航到: {url}")
            
            if not self._connected:
                raise BrowserException("浏览器未连接")
            
            # 设置页面加载超时
            self.driver.set_page_load_timeout(timeout)
            
            # 导航到URL
            self.driver.get(url)
            
            # 等待页面加载完成
            WebDriverWait(self.driver, timeout).until(
                lambda d: d.execute_script("return document.readyState") == "complete"
            )
            
            # 更新当前状态
            self._current_url = self.driver.current_url
            self._page_title = self.driver.title
            
            self.logger.info(f"页面加载完成: {self._page_title}")
            return True
            
        except TimeoutException:
            self.logger.error(f"页面加载超时: {url}")
            return False
        except Exception as e:
            self.logger.error(f"导航失败: {e}")
            return False
    
    def refresh(self) -> bool:
        """刷新当前页面"""
        try:
            if not self._connected:
                raise BrowserException("浏览器未连接")
            
            self.driver.refresh()
            self.logger.info("页面已刷新")
            return True
            
        except Exception as e:
            self.logger.error(f"刷新页面失败: {e}")
            return False
    
    def execute_script(self, script: str, *args) -> Any:
        """
        执行JavaScript脚本
        
        Args:
            script: JavaScript代码
            *args: 传递给脚本的参数
            
        Returns:
            脚本执行结果
        """
        try:
            if not self._connected:
                raise BrowserException("浏览器未连接")
            
            result = self.driver.execute_script(script, *args)
            self.logger.debug(f"执行脚本成功: {script[:50]}...")
            return result
            
        except Exception as e:
            self.logger.error(f"执行脚本失败: {e}")
            raise BrowserException(f"脚本执行失败: {e}")
    
    def find_element(self, by: By, value: str, timeout: int = 10) -> Optional[Any]:
        """
        查找元素
        
        Args:
            by: 查找方式
            value: 查找值
            timeout: 等待超时时间
            
        Returns:
            元素对象或None
        """
        try:
            if not self._connected:
                raise BrowserException("浏览器未连接")
            
            element = WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((by, value))
            )
            return element
            
        except TimeoutException:
            self.logger.debug(f"元素未找到: {by}={value}")
            return None
        except Exception as e:
            self.logger.error(f"查找元素失败: {e}")
            return None
    
    def find_elements(self, by: By, value: str) -> List[Any]:
        """
        查找多个元素
        
        Args:
            by: 查找方式
            value: 查找值
            
        Returns:
            元素列表
        """
        try:
            if not self._connected:
                raise BrowserException("浏览器未连接")
            
            elements = self.driver.find_elements(by, value)
            return elements
            
        except Exception as e:
            self.logger.error(f"查找多个元素失败: {e}")
            return []
    
    def click_element(self, element: Any, human_like: bool = True) -> bool:
        """
        点击元素
        
        Args:
            element: 目标元素
            human_like: 是否模拟人类点击
            
        Returns:
            bool: 点击是否成功
        """
        try:
            if human_like:
                # 模拟人类点击：滚动到元素、随机延迟、鼠标移动
                self.scroll_to_element(element)
                self.human_like_delay()
                
                # 使用ActionChains模拟真实点击
                actions = ActionChains(self.driver)
                actions.move_to_element(element).click().perform()
            else:
                element.click()
            
            self.logger.debug("元素点击成功")
            return True
            
        except ElementNotInteractableException:
            self.logger.warning("元素不可交互，尝试JavaScript点击")
            try:
                self.driver.execute_script("arguments[0].click();", element)
                return True
            except Exception as e:
                self.logger.error(f"JavaScript点击失败: {e}")
                return False
        except Exception as e:
            self.logger.error(f"点击元素失败: {e}")
            return False
    
    def input_text(self, element: Any, text: str, human_like: bool = True) -> bool:
        """
        输入文本
        
        Args:
            element: 输入框元素
            text: 要输入的文本
            human_like: 是否模拟人类输入
            
        Returns:
            bool: 输入是否成功
        """
        try:
            # 清空输入框
            element.clear()
            
            if human_like:
                # 模拟人类输入：逐个字符输入，随机延迟
                for char in text:
                    element.send_keys(char)
                    self.human_like_delay(0.1, 0.3)
            else:
                element.send_keys(text)
            
            self.logger.debug(f"文本输入成功: {text[:20]}...")
            return True
            
        except Exception as e:
            self.logger.error(f"文本输入失败: {e}")
            return False
    
    def scroll_to_element(self, element: Any) -> bool:
        """
        滚动到元素位置
        
        Args:
            element: 目标元素
            
        Returns:
            bool: 滚动是否成功
        """
        try:
            self.driver.execute_script("arguments[0].scrollIntoView(true);", element)
            self.human_like_delay(0.5, 1.0)
            return True
        except Exception as e:
            self.logger.error(f"滚动到元素失败: {e}")
            return False
    
    def take_screenshot(self, filename: Optional[str] = None) -> Optional[str]:
        """
        截取屏幕截图
        
        Args:
            filename: 截图文件名，如果为None则自动生成
            
        Returns:
            str: 截图文件路径
        """
        try:
            if not self._connected:
                raise BrowserException("浏览器未连接")
            
            if not filename:
                timestamp = int(time.time())
                filename = f"screenshot_{timestamp}.png"
            
            screenshot_dir = Path("screenshots")
            screenshot_dir.mkdir(exist_ok=True)
            filepath = screenshot_dir / filename
            
            self.driver.save_screenshot(str(filepath))
            self.logger.debug(f"截图已保存: {filepath}")
            return str(filepath)
            
        except Exception as e:
            self.logger.error(f"截图失败: {e}")
            return None
    
    def wait_for_element(self, by: By, value: str, timeout: int = 10, 
                        condition: str = "presence") -> Optional[Any]:
        """
        等待元素出现
        
        Args:
            by: 查找方式
            value: 查找值
            timeout: 等待超时时间
            condition: 等待条件 (presence, visible, clickable)
            
        Returns:
            元素对象或None
        """
        try:
            if not self._connected:
                raise BrowserException("浏览器未连接")
            
            wait = WebDriverWait(self.driver, timeout)
            
            if condition == "presence":
                element = wait.until(EC.presence_of_element_located((by, value)))
            elif condition == "visible":
                element = wait.until(EC.visibility_of_element_located((by, value)))
            elif condition == "clickable":
                element = wait.until(EC.element_to_be_clickable((by, value)))
            else:
                raise ValueError(f"无效的等待条件: {condition}")
            
            return element
            
        except TimeoutException:
            self.logger.debug(f"等待元素超时: {by}={value}, 条件: {condition}")
            return None
        except Exception as e:
            self.logger.error(f"等待元素失败: {e}")
            return None
    
    def switch_to_frame(self, frame_reference: Union[str, int, Any]) -> bool:
        """
        切换到iframe
        
        Args:
            frame_reference: iframe标识符
            
        Returns:
            bool: 切换是否成功
        """
        try:
            if not self._connected:
                raise BrowserException("浏览器未连接")
            
            self.driver.switch_to.frame(frame_reference)
            self.logger.debug(f"切换到iframe: {frame_reference}")
            return True
            
        except Exception as e:
            self.logger.error(f"切换iframe失败: {e}")
            return False
    
    def switch_to_default_content(self) -> bool:
        """切换回主文档"""
        try:
            if not self._connected:
                raise BrowserException("浏览器未连接")
            
            self.driver.switch_to.default_content()
            self.logger.debug("切换回主文档")
            return True
            
        except Exception as e:
            self.logger.error(f"切换回主文档失败: {e}")
            return False
    
    def get_current_url(self) -> str:
        """获取当前URL"""
        if self._connected and self.driver:
            return self.driver.current_url
        return ""
    
    def get_page_title(self) -> str:
        """获取页面标题"""
        if self._connected and self.driver:
            return self.driver.title
        return ""
    
    def get_page_source(self) -> str:
        """获取页面源代码"""
        if self._connected and self.driver:
            return self.driver.page_source
        return ""
    
    def human_like_delay(self, min_delay: float = 1.0, max_delay: float = 3.0):
        """
        模拟人类操作的随机延迟
        
        Args:
            min_delay: 最小延迟时间
            max_delay: 最大延迟时间
        """
        delay = random.uniform(min_delay, max_delay)
        time.sleep(delay)
    
    def is_connected(self) -> bool:
        """检查浏览器是否已连接"""
        return self._connected and self.driver is not None
    
    def is_page_loaded(self, timeout: int = 10) -> bool:
        """检查页面是否加载完成"""
        try:
            if not self._connected:
                return False
            
            WebDriverWait(self.driver, timeout).until(
                lambda d: d.execute_script("return document.readyState") == "complete"
            )
            return True
            
        except TimeoutException:
            return False
        except Exception:
            return False
    
    def is_element_visible(self, by: By, value: str) -> bool:
        """检查元素是否可见"""
        try:
            element = self.find_element(by, value)
            return element is not None and element.is_displayed()
        except Exception:
            return False
    
    def close_current_tab(self) -> bool:
        """关闭当前标签页"""
        try:
            if not self._connected:
                return False
            
            if len(self.driver.window_handles) > 1:
                self.driver.close()
                self.driver.switch_to.window(self.driver.window_handles[-1])
                self.logger.debug("已关闭当前标签页")
            
            return True
            
        except Exception as e:
            self.logger.error(f"关闭标签页失败: {e}")
            return False
    
    def open_new_tab(self, url: str = "") -> bool:
        """打开新标签页"""
        try:
            if not self._connected:
                return False
            
            # 使用JavaScript打开新标签页
            script = f"window.open('{url}', '_blank');"
            self.driver.execute_script(script)
            
            # 切换到新标签页
            self.driver.switch_to.window(self.driver.window_handles[-1])
            self.logger.debug("已打开新标签页")
            return True
            
        except Exception as e:
            self.logger.error(f"打开新标签页失败: {e}")
            return False
    
    def switch_to_tab(self, index: int) -> bool:
        """切换到指定标签页"""
        try:
            if not self._connected:
                return False
            
            if 0 <= index < len(self.driver.window_handles):
                self.driver.switch_to.window(self.driver.window_handles[index])
                self.logger.debug(f"已切换到标签页 {index}")
                return True
            else:
                self.logger.warning(f"无效的标签页索引: {index}")
                return False
                
        except Exception as e:
            self.logger.error(f"切换标签页失败: {e}")
            return False
    
    def get_cookies(self) -> List[Dict[str, Any]]:
        """获取当前页面的cookies"""
        try:
            if not self._connected:
                return []
            
            return self.driver.get_cookies()
            
        except Exception as e:
            self.logger.error(f"获取cookies失败: {e}")
            return []
    
    def add_cookie(self, cookie: Dict[str, Any]) -> bool:
        """添加cookie"""
        try:
            if not self._connected:
                return False
            
            self.driver.add_cookie(cookie)
            self.logger.debug(f"已添加cookie: {cookie.get('name', 'unknown')}")
            return True
            
        except Exception as e:
            self.logger.error(f"添加cookie失败: {e}")
            return False
    
    def delete_cookie(self, name: str) -> bool:
        """删除指定cookie"""
        try:
            if not self._connected:
                return False
            
            self.driver.delete_cookie(name)
            self.logger.debug(f"已删除cookie: {name}")
            return True
            
        except Exception as e:
            self.logger.error(f"删除cookie失败: {e}")
            return False
    
    def delete_all_cookies(self) -> bool:
        """删除所有cookies"""
        try:
            if not self._connected:
                return False
            
            self.driver.delete_all_cookies()
            self.logger.debug("已删除所有cookies")
            return True
            
        except Exception as e:
            self.logger.error(f"删除所有cookies失败: {e}")
            return False
