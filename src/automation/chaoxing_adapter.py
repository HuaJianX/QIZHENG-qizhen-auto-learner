# -*- coding: utf-8 -*-
"""
超星学习通专用适配器
针对超星学习通网页结构的专门实现
"""

import time
import logging
import re
import random
from typing import Optional, List, Dict, Any, Tuple
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    ElementNotInteractableException,
    StaleElementReferenceException,
)

from .browser_connector import BrowserConnector
from ..core.exceptions import AutomationException


class ChaoxingAdapter:
    """超星学习通适配器类"""
    
    def __init__(self, browser: BrowserConnector):
        self.browser = browser
        self.logger = logging.getLogger(__name__)
        
        # 超星学习通特定的选择器
        self.selectors = {
            # 视频相关
            "video_player": [
                "video",
                ".video-js video",
                "#video_html5_api",
                ".dplayer-video",
                "iframe[src*='video']"
            ],
            "play_button": [
                ".vjs-big-play-button",
                ".play-btn",
                ".video-play-btn",
                "button[aria-label='播放']",
                ".dplayer-play-icon"
            ],
            "video_progress": [
                ".vjs-progress-holder",
                ".video-progress",
                ".progress-bar",
                "progress"
            ],
            "video_time": [
                ".vjs-current-time",
                ".current-time",
                ".time-current"
            ],
            "video_duration": [
                ".vjs-duration",
                ".duration",
                ".time-total"
            ],
            
            # 答题弹窗
            "question_popup": [
                ".popup-question",
                ".question-dialog",
                ".modal-question",
                ".ant-modal-content",
                "[class*='question'][class*='popup']",
                "[class*='question'][class*='dialog']"
            ],
            "question_title": [
                ".question-title",
                ".question-text",
                ".question-content",
                "h3",
                "h4",
                "[class*='question'][class*='title']"
            ],
            "question_options": [
                ".option-item",
                ".answer-option",
                ".choice-item",
                "label",
                "[class*='option']"
            ],
            "question_submit": [
                ".submit-btn",
                ".confirm-btn",
                "button:contains('提交')",
                "button:contains('确定')",
                "[class*='submit']"
            ],
            "question_close": [
                ".close-btn",
                ".cancel-btn",
                ".modal-close",
                "[aria-label='关闭']"
            ],
            
            # 章节测验
            "quiz_container": [
                ".exam-container",
                ".quiz-container",
                ".homework-container",
                "[class*='exam']",
                "[class*='quiz']"
            ],
            "quiz_question": [
                ".question-item",
                ".exam-question",
                ".homework-question",
                "[class*='question']"
            ],
            "quiz_next": [
                ".next-page",
                ".next-question",
                "button:contains('下一题')",
                "button:contains('下一')",
                "[class*='next']"
            ],
            "quiz_submit": [
                ".submit-exam",
                ".finish-btn",
                "button:contains('提交')",
                "button:contains('完成')"
            ],
            
            # 章节列表
            "chapter_list": [
                ".chapter-list",
                ".chapter-items",
                ".catalog-list"
            ],
            "chapter_item": [
                ".chapter-item",
                ".catalog-item",
                "[class*='chapter']"
            ],
            "task_point": [
                ".task-point",
                ".task-item",
                "[class*='task']"
            ]
        }
        
        # 超星学习通URL模式
        self.url_patterns = {
            "course_study": r"mooc1-.*\.chaoxing\.com/mycourse/studentstudy",
            "video_play": r"mooc1-.*\.chaoxing\.com/work/view",
            "quiz_page": r"mooc1-.*\.chaoxing\.com/work/doHomeWorkNew",
            "login": r"passport2\.chaoxing\.com/login"
        }
    
    def detect_page_type(self, url: Optional[str] = None) -> str:
        """
        检测当前页面类型
        
        Returns:
            str: 页面类型 (course_study, video_play, quiz_page, login, unknown)
        """
        if not url:
            url = self.browser.get_current_url()
        
        for page_type, pattern in self.url_patterns.items():
            if re.search(pattern, url):
                return page_type
        
        return "unknown"
    
    def find_video_element(self, timeout: int = 10) -> Optional[Any]:
        """
        查找视频元素（支持iframe嵌套）
        
        Returns:
            视频元素或None
        """
        try:
            # 首先尝试在主页面查找
            for selector in self.selectors["video_player"]:
                try:
                    if selector.startswith("iframe"):
                        # 处理iframe情况
                        iframe = self.browser.find_element(By.CSS_SELECTOR, selector, timeout=5)
                        if iframe:
                            # 切换到iframe
                            self.browser.driver.switch_to.frame(iframe)
                            # 在iframe中查找video
                            video = self.browser.driver.find_element(By.TAG_NAME, "video")
                            if video:
                                return video
                            self.browser.driver.switch_to.default_content()
                    else:
                        element = self.browser.find_element(By.CSS_SELECTOR, selector, timeout=5)
                        if element and element.tag_name.lower() == "video":
                            return element
                except (NoSuchElementException, TimeoutException):
                    continue
            
            # 尝试通过JavaScript查找
            video = self.browser.execute_script("""
                // 查找所有video元素
                var videos = document.getElementsByTagName('video');
                if (videos.length > 0) return videos[0];
                
                // 查找iframe中的video
                var iframes = document.getElementsByTagName('iframe');
                for (var i = 0; i < iframes.length; i++) {
                    try {
                        var iframeDoc = iframes[i].contentDocument || iframes[i].contentWindow.document;
                        var iframeVideos = iframeDoc.getElementsByTagName('video');
                        if (iframeVideos.length > 0) return iframeVideos[0];
                    } catch(e) {}
                }
                
                return null;
            """)
            
            return video
            
        except Exception as e:
            self.logger.error(f"查找视频元素失败: {e}")
            return None
    
    def get_video_status(self) -> Dict[str, Any]:
        """
        获取视频播放状态
        
        Returns:
            包含视频状态的字典
        """
        try:
            video = self.find_video_element()
            if not video:
                return {"found": False}
            
            status = self.browser.execute_script("""
                var video = arguments[0];
                return {
                    currentTime: video.currentTime || 0,
                    duration: video.duration || 0,
                    paused: video.paused,
                    ended: video.ended,
                    volume: video.volume,
                    muted: video.muted,
                    playbackRate: video.playbackRate,
                    readyState: video.readyState,
                    buffered: video.buffered.length > 0 ? 
                        video.buffered.end(video.buffered.length - 1) : 0
                };
            """, video)
            
            status["found"] = True
            status["progress"] = (
                status["currentTime"] / status["duration"] * 100 
                if status["duration"] > 0 else 0
            )
            
            return status
            
        except Exception as e:
            self.logger.error(f"获取视频状态失败: {e}")
            return {"found": False, "error": str(e)}
    
    def play_video(self) -> bool:
        """
        播放视频
        
        Returns:
            bool: 是否成功
        """
        try:
            video = self.find_video_element()
            if not video:
                # 尝试点击播放按钮
                for selector in self.selectors["play_button"]:
                    try:
                        play_btn = self.browser.find_element(By.CSS_SELECTOR, selector, timeout=5)
                        if play_btn and play_btn.is_displayed():
                            self.browser.click_element(play_btn, human_like=True)
                            time.sleep(1)
                            break
                    except (NoSuchElementException, TimeoutException):
                        continue
            
            # 使用JavaScript播放
            if video:
                self.browser.execute_script("arguments[0].play();", video)
                time.sleep(0.5)
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"播放视频失败: {e}")
            return False
    
    def detect_question_popup(self) -> Optional[Dict[str, Any]]:
        """
        检测答题弹窗
        
        Returns:
            弹窗信息字典或None
        """
        try:
            # 检查所有可能的弹窗选择器
            for selector in self.selectors["question_popup"]:
                try:
                    popup = self.browser.find_element(By.CSS_SELECTOR, selector, timeout=2)
                    if popup and popup.is_displayed():
                        # 提取题目信息
                        question_info = self._extract_question_info(popup)
                        if question_info:
                            return {
                                "element": popup,
                                "question": question_info,
                                "type": self._detect_question_type(popup)
                            }
                except (NoSuchElementException, TimeoutException):
                    continue
            
            return None
            
        except Exception as e:
            self.logger.error(f"检测弹窗失败: {e}")
            return None
    
    def _extract_question_info(self, popup_element: Any) -> Optional[Dict[str, Any]]:
        """提取题目信息"""
        try:
            # 提取题目文本
            question_text = ""
            for selector in self.selectors["question_title"]:
                try:
                    title_elem = popup_element.find_element(By.CSS_SELECTOR, selector)
                    question_text = title_elem.text.strip()
                    if question_text:
                        break
                except NoSuchElementException:
                    continue
            
            # 提取选项
            options = []
            for selector in self.selectors["question_options"]:
                try:
                    option_elems = popup_element.find_elements(By.CSS_SELECTOR, selector)
                    for opt in option_elems:
                        opt_text = opt.text.strip()
                        if opt_text:
                            options.append({
                                "text": opt_text,
                                "element": opt
                            })
                    if options:
                        break
                except NoSuchElementException:
                    continue
            
            return {
                "question": question_text,
                "options": options
            }
            
        except Exception as e:
            self.logger.error(f"提取题目信息失败: {e}")
            return None
    
    def _detect_question_type(self, popup_element: Any) -> str:
        """检测题目类型"""
        try:
            # 检查单选按钮
            radios = popup_element.find_elements(By.CSS_SELECTOR, "input[type='radio']")
            if radios:
                return "single_choice"
            
            # 检查复选框
            checkboxes = popup_element.find_elements(By.CSS_SELECTOR, "input[type='checkbox']")
            if checkboxes:
                return "multiple_choice"
            
            # 检查判断题（通常只有两个选项：正确/错误）
            options = popup_element.find_elements(By.CSS_SELECTOR, ".option-item")
            if len(options) == 2:
                option_texts = [opt.text.strip() for opt in options]
                if any("正确" in text or "错误" in text or "对" in text or "错" in text 
                       for text in option_texts):
                    return "judgment"
            
            return "unknown"
            
        except Exception as e:
            self.logger.error(f"检测题目类型失败: {e}")
            return "unknown"
    
    def answer_popup_question(self, answer: str, question_type: str = "single_choice") -> bool:
        """
        回答弹窗题目
        
        Args:
            answer: 答案（选项文本或索引）
            question_type: 题目类型
            
        Returns:
            bool: 是否成功
        """
        try:
            popup_info = self.detect_question_popup()
            if not popup_info:
                return False
            
            popup = popup_info["element"]
            options = popup_info["question"]["options"]
            
            # 根据答案选择选项
            if question_type == "single_choice":
                # 单选题：选择匹配的选项
                for i, opt in enumerate(options):
                    if answer in opt["text"] or str(i) == str(answer):
                        # 点击选项
                        self.browser.click_element(opt["element"], human_like=True)
                        time.sleep(0.5)
                        break
            
            elif question_type == "multiple_choice":
                # 多选题：选择多个选项
                answers = answer.split(",") if isinstance(answer, str) else answer
                for ans in answers:
                    for opt in options:
                        if ans in opt["text"]:
                            self.browser.click_element(opt["element"], human_like=True)
                            time.sleep(0.3)
            
            # 提交答案
            time.sleep(1)  # 模拟思考时间
            for selector in self.selectors["question_submit"]:
                try:
                    submit_btn = popup.find_element(By.CSS_SELECTOR, selector)
                    if submit_btn and submit_btn.is_displayed():
                        self.browser.click_element(submit_btn, human_like=True)
                        time.sleep(1)
                        return True
                except NoSuchElementException:
                    continue
            
            return False
            
        except Exception as e:
            self.logger.error(f"回答弹窗题目失败: {e}")
            return False
    
    def find_quiz_questions(self) -> List[Dict[str, Any]]:
        """
        查找章节测验中的所有题目
        
        Returns:
            题目列表
        """
        try:
            questions = []
            
            for selector in self.selectors["quiz_question"]:
                try:
                    question_elems = self.browser.find_elements(By.CSS_SELECTOR, selector)
                    for q_elem in question_elems:
                        if q_elem.is_displayed():
                            question_info = self._extract_question_info(q_elem)
                            if question_info:
                                questions.append({
                                    "element": q_elem,
                                    "question": question_info,
                                    "type": self._detect_question_type(q_elem)
                                })
                    if questions:
                        break
                except NoSuchElementException:
                    continue
            
            return questions
            
        except Exception as e:
            self.logger.error(f"查找测验题目失败: {e}")
            return []

    def scan_tasks_on_current_page(self) -> List[Dict[str, Any]]:
        """从当前页面扫描可能的学习任务URL（视频/测验等）"""
        tasks: List[Dict[str, Any]] = []
        try:
            script = """
                function collectTasks(doc) {
                    var links = Array.from(doc.querySelectorAll('a[href]'));
                    var items = [];
                    links.forEach(function(a) {
                        var href = a.href || '';
                        if (!href) return;
                        if (href.indexOf('mooc1-') === -1 && href.indexOf('chaoxing.com') === -1) return;
                        if (href.indexOf('studentstudy') === -1 &&
                            href.indexOf('doHomeWorkNew') === -1 &&
                            href.indexOf('work/view') === -1) {
                            return;
                        }
                        var text = (a.innerText || a.textContent || '').trim();
                        items.push({ href: href, text: text });
                    });
                    return items;
                }
                var results = collectTasks(document) || [];
                var iframes = Array.from(document.getElementsByTagName('iframe'));
                iframes.forEach(function(iframe) {
                    try {
                        var doc = iframe.contentDocument || iframe.contentWindow.document;
                        if (doc) {
                            results = results.concat(collectTasks(doc) || []);
                        }
                    } catch (e) {}
                });
                var seen = {};
                var uniq = [];
                results.forEach(function(it) {
                    if (!seen[it.href]) {
                        seen[it.href] = true;
                        uniq.push(it);
                    }
                });
                return uniq;
            """
            raw = self.browser.execute_script(script) or []
            for idx, item in enumerate(raw, start=1):
                url = item.get("href") or item.get("url")
                if not url:
                    continue
                text = (item.get("text") or "").strip() or url
                if (
                    "doHomeWorkNew" in url
                    or "work/view" in url
                    or "exam" in url
                    or "quiz" in url
                ):
                    ttype = "quiz"
                else:
                    ttype = "video"
                tasks.append(
                    {
                        "id": f"task-{idx}",
                        "type": ttype,
                        "title": text[:120],
                        "url": url,
                    }
                )
        except Exception as e:
            self.logger.error(f"扫描当前页面任务失败: {e}")
        return tasks

    def simulate_human_behavior(self):
        """模拟人类观看行为"""
        try:
            # 随机暂停/继续（低概率）
            if time.time() % 100 < 2:  # 2%概率
                video = self.find_video_element()
                if video:
                    status = self.get_video_status()
                    if not status.get("paused"):
                        self.browser.execute_script("arguments[0].pause();", video)
                        time.sleep(random.uniform(2, 5))
                        self.browser.execute_script("arguments[0].play();", video)
            
            # 随机调整音量（低概率）
            if time.time() % 200 < 1:  # 0.5%概率
                video = self.find_video_element()
                if video:
                    current_volume = self.browser.execute_script(
                        "return arguments[0].volume;", video
                    )
                    new_volume = max(0.1, min(1.0, current_volume + random.uniform(-0.1, 0.1)))
                    self.browser.execute_script(
                        "arguments[0].volume = arguments[1];", video, new_volume
                    )
            
        except Exception as e:
            self.logger.debug(f"模拟人类行为失败: {e}")

