# -*- coding: utf-8 -*-
"""
登录管理器
处理超星学习通的登录流程，支持手动登录和Cookie保存
"""

import time
import json
import logging
from typing import Optional, Dict, Any
from pathlib import Path
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    ElementNotInteractableException,
    InvalidSessionIdException,
)

from .browser_connector import BrowserConnector
from ..core.exceptions import AutomationException


class LoginManager:
    """登录管理器类"""
    
    def __init__(self, browser: BrowserConnector):
        self.browser = browser
        self.logger = logging.getLogger(__name__)
        
        # Cookie存储路径
        self.cookie_file = Path("cache") / "chaoxing_cookies.json"
        self.cookie_file.parent.mkdir(exist_ok=True)
        
        # 登录页面URL
        self.login_url = "https://passport2.chaoxing.com/login"
        
        # 登录页面选择器
        self.selectors = {
            "username_input": [
                "input[name='uname']",
                "input[type='text']",
                "#uname",
                ".uname",
                "input[placeholder*='账号']",
                "input[placeholder*='手机号']"
            ],
            "password_input": [
                "input[name='password']",
                "input[type='password']",
                "#password",
                ".password",
                "input[placeholder*='密码']"
            ],
            "login_button": [
                "button[type='submit']",
                ".login-btn",
                ".btn-login",
                "button:contains('登录')",
                "input[type='submit']"
            ],
            "verify_code": [
                ".verify-code",
                "#verifyCode",
                "input[name='verifyCode']",
                "img[alt*='验证码']"
            ],
            "login_success_indicator": [
                ".user-info",
                ".user-name",
                "[class*='user']",
                ".avatar"
            ]
        }
    
    def check_login_status(self, timeout: int = 5) -> bool:
        """
        检查当前是否已登录
        
        Returns:
            bool: 是否已登录
        """
        try:
            # 如果浏览器已断开或会话失效，直接返回未登录
            if not self.browser.is_connected():
                return False

            current_url = self.browser.get_current_url()
            
            # 如果当前在登录页面，肯定未登录
            if "passport2.chaoxing.com/login" in current_url:
                return False
            
            # 尝试访问需要登录的页面来检测
            # 检查页面中是否有用户信息元素
            for selector in self.selectors["login_success_indicator"]:
                try:
                    element = self.browser.find_element(By.CSS_SELECTOR, selector, timeout=timeout)
                    if element and element.is_displayed():
                        self.logger.info("检测到已登录状态")
                        return True
                except (NoSuchElementException, TimeoutException):
                    continue
            
            # 检查URL是否包含用户相关路径
            if "mycourse" in current_url or "work" in current_url:
                # 如果在课程或作业页面，检查是否有登录跳转
                page_source = self.browser.get_page_source()
                if "登录" in page_source[:1000] and "passport" in page_source[:1000]:
                    return False
                return True
            
            return False
            
        except InvalidSessionIdException:
            # 会话失效时不要反复抛错，返回未登录以便上层重新连接
            self.logger.warning("浏览器会话已失效，将视为未登录")
            return False
        except Exception as e:
            self.logger.error(f"检查登录状态失败: {e}")
            return False
    
    def load_cookies(self) -> bool:
        """
        从文件加载Cookie
        
        Returns:
            bool: 是否成功加载
        """
        try:
            if not self.cookie_file.exists():
                self.logger.debug("Cookie文件不存在")
                return False
            
            with open(self.cookie_file, 'r', encoding='utf-8') as f:
                cookies = json.load(f)
            
            if not cookies:
                return False
            
            # 先访问登录页面以设置域名
            self.browser.navigate_to(self.login_url, timeout=10)
            time.sleep(1)
            
            # 添加Cookie
            for cookie in cookies:
                try:
                    # 移除可能导致问题的字段
                    cookie.pop('sameSite', None)
                    self.browser.driver.add_cookie(cookie)
                except Exception as e:
                    self.logger.debug(f"添加Cookie失败: {e}")
                    continue
            
            # 刷新页面使Cookie生效
            self.browser.refresh()
            time.sleep(2)
            
            # 检查登录状态
            if self.check_login_status():
                self.logger.info("Cookie登录成功")
                return True
            else:
                self.logger.warning("Cookie已过期或无效")
                return False
                
        except Exception as e:
            self.logger.error(f"加载Cookie失败: {e}")
            return False
    
    def save_cookies(self) -> bool:
        """
        保存当前Cookie到文件
        
        Returns:
            bool: 是否成功保存
        """
        try:
            cookies = self.browser.get_cookies()
            if not cookies:
                self.logger.warning("没有可保存的Cookie")
                return False
            
            with open(self.cookie_file, 'w', encoding='utf-8') as f:
                json.dump(cookies, f, ensure_ascii=False, indent=2)
            
            self.logger.info(f"Cookie已保存到: {self.cookie_file}")
            return True
            
        except Exception as e:
            self.logger.error(f"保存Cookie失败: {e}")
            return False
    
    def manual_login(self, wait_time: int = 300) -> bool:
        """
        手动登录（等待用户操作）
        
        Args:
            wait_time: 最大等待时间（秒），默认5分钟
            
        Returns:
            bool: 是否登录成功
        """
        try:
            self.logger.info("开始手动登录流程...")
            
            # 导航到登录页面
            if not self.browser.navigate_to(self.login_url, timeout=30):
                self.logger.error("无法访问登录页面")
                return False
            
            self.logger.info("请在浏览器中完成登录操作...")
            self.logger.info(f"等待最多 {wait_time} 秒...")
            
            # 等待登录完成
            start_time = time.time()
            while time.time() - start_time < wait_time:
                if self.check_login_status():
                    self.logger.info("登录成功！")
                    # 保存Cookie
                    self.save_cookies()
                    return True
                
                time.sleep(2)
            
            self.logger.warning("登录超时")
            return False
            
        except Exception as e:
            self.logger.error(f"手动登录失败: {e}")
            return False
    
    def auto_login(self, username: str, password: str) -> bool:
        """
        自动登录（使用账号密码）
        
        Args:
            username: 用户名（手机号或学号）
            password: 密码
            
        Returns:
            bool: 是否登录成功
        """
        try:
            self.logger.info("开始自动登录...")
            
            # 导航到登录页面
            if not self.browser.navigate_to(self.login_url, timeout=30):
                self.logger.error("无法访问登录页面")
                return False
            
            time.sleep(2)
            
            # 查找并填写用户名
            username_filled = False
            for selector in self.selectors["username_input"]:
                try:
                    username_input = self.browser.find_element(By.CSS_SELECTOR, selector, timeout=5)
                    if username_input and username_input.is_displayed():
                        username_input.clear()
                        self.browser.input_text(username_input, username, human_like=True)
                        username_filled = True
                        self.logger.debug(f"已填写用户名: {selector}")
                        break
                except (NoSuchElementException, TimeoutException, ElementNotInteractableException):
                    continue
            
            if not username_filled:
                self.logger.error("无法找到用户名输入框")
                return False
            
            time.sleep(1)
            
            # 查找并填写密码
            password_filled = False
            for selector in self.selectors["password_input"]:
                try:
                    password_input = self.browser.find_element(By.CSS_SELECTOR, selector, timeout=5)
                    if password_input and password_input.is_displayed():
                        password_input.clear()
                        self.browser.input_text(password_input, password, human_like=True)
                        password_filled = True
                        self.logger.debug(f"已填写密码: {selector}")
                        break
                except (NoSuchElementException, TimeoutException, ElementNotInteractableException):
                    continue
            
            if not password_filled:
                self.logger.error("无法找到密码输入框")
                return False
            
            time.sleep(1)
            
            # 检查是否需要验证码
            verify_code_needed = False
            for selector in self.selectors["verify_code"]:
                try:
                    verify_elem = self.browser.find_element(By.CSS_SELECTOR, selector, timeout=2)
                    if verify_elem and verify_elem.is_displayed():
                        verify_code_needed = True
                        self.logger.warning("检测到需要验证码，自动登录无法完成")
                        self.logger.info("请切换到手动登录模式")
                        return False
                except (NoSuchElementException, TimeoutException):
                    continue
            
            # 点击登录按钮
            login_clicked = False
            for selector in self.selectors["login_button"]:
                try:
                    login_btn = self.browser.find_element(By.CSS_SELECTOR, selector, timeout=5)
                    if login_btn and login_btn.is_displayed():
                        self.browser.click_element(login_btn, human_like=True)
                        login_clicked = True
                        self.logger.debug(f"已点击登录按钮: {selector}")
                        break
                except (NoSuchElementException, TimeoutException, ElementNotInteractableException):
                    continue
            
            if not login_clicked:
                self.logger.error("无法找到登录按钮")
                return False
            
            # 等待登录完成
            time.sleep(3)
            
            # 检查登录状态
            if self.check_login_status(timeout=10):
                self.logger.info("自动登录成功！")
                # 保存Cookie
                self.save_cookies()
                return True
            else:
                self.logger.warning("登录失败，可能是账号密码错误或需要验证码")
                return False
            
        except Exception as e:
            self.logger.error(f"自动登录失败: {e}")
            return False
    
    def ensure_logged_in(self, username: Optional[str] = None, 
                        password: Optional[str] = None,
                        use_cookie: bool = True,
                        manual_fallback: bool = True) -> bool:
        """
        确保已登录（尝试多种方式）
        
        Args:
            username: 用户名（可选，用于自动登录）
            password: 密码（可选，用于自动登录）
            use_cookie: 是否尝试使用Cookie登录
            manual_fallback: Cookie失败时是否允许手动登录
            
        Returns:
            bool: 是否登录成功
        """
        # #region agent log
        try:
            with open(r"d:\启真\qizhen-auto-learner\.cursor\debug.log", "a", encoding="utf-8") as _f:
                _f.write(json.dumps({
                    "sessionId": "debug-session",
                    "runId": "pre-fix",
                    "hypothesisId": "H1",
                    "location": "login_manager.py:ensure_logged_in:entry",
                    "message": "ensure_logged_in called",
                    "data": {
                        "use_cookie": use_cookie,
                        "has_username": bool(username),
                        "manual_fallback": manual_fallback
                    },
                    "timestamp": time.time()
                }) + "\n")
        except Exception:
            pass
        # #endregion agent log
        # 1. 检查当前登录状态
        if self.check_login_status():
            self.logger.info("当前已登录")
            return True
        
        # 2. 尝试使用Cookie登录
        if use_cookie:
            self.logger.info("尝试使用Cookie登录...")
            if self.load_cookies():
                if self.check_login_status():
                    # #region agent log
                    try:
                        with open(r"d:\启真\qizhen-auto-learner\.cursor\debug.log", "a", encoding="utf-8") as _f:
                            _f.write(json.dumps({
                                "sessionId": "debug-session",
                                "runId": "pre-fix",
                                "hypothesisId": "H2",
                                "location": "login_manager.py:ensure_logged_in:cookie",
                                "message": "cookie login success",
                                "data": {},
                                "timestamp": time.time()
                            }) + "\n")
                    except Exception:
                        pass
                    # #endregion agent log
                    return True
        
        # 3. 尝试自动登录
        if username and password:
            self.logger.info("尝试自动登录...")
            auto_ok = self.auto_login(username, password)
            # #region agent log
            try:
                with open(r"d:\启真\qizhen-auto-learner\.cursor\debug.log", "a", encoding="utf-8") as _f:
                    _f.write(json.dumps({
                        "sessionId": "debug-session",
                        "runId": "pre-fix",
                        "hypothesisId": "H3",
                        "location": "login_manager.py:ensure_logged_in:auto",
                        "message": "auto login result",
                        "data": {"auto_ok": auto_ok},
                        "timestamp": time.time()
                    }) + "\n")
            except Exception:
                pass
            # #endregion agent log
            if auto_ok:
                return True
        
        # 4. 手动登录
        if manual_fallback:
            self.logger.info("切换到手动登录模式...")
            manual_ok = self.manual_login()
            # #region agent log
            try:
                with open(r"d:\启真\qizhen-auto-learner\.cursor\debug.log", "a", encoding="utf-8") as _f:
                    _f.write(json.dumps({
                        "sessionId": "debug-session",
                        "runId": "pre-fix",
                        "hypothesisId": "H4",
                        "location": "login_manager.py:ensure_logged_in:manual",
                        "message": "manual login result",
                        "data": {"manual_ok": manual_ok},
                        "timestamp": time.time()
                    }) + "\n")
            except Exception:
                pass
            # #endregion agent log
            return manual_ok
        
        self.logger.error("所有登录方式均失败")
        return False

