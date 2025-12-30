# -*- coding: utf-8 -*-
"""
章节测验处理器
自动完成整个章节测验，包括多页题目的遍历和处理
"""

import time
import logging
import re
from typing import Optional, List, Dict, Any, Tuple
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from selenium.webdriver.common.by import By
from ..core.exceptions import AutomationException
from .browser_connector import BrowserConnector
from .answer_executor import AnswerExecutor, QuestionElement, QuestionType, AnswerInfo
from .ocr_engine import OCREngine, QuestionInfo
from ..ai.qwen_local_model import QwenLocalModel, GenerationResult


class QuizStatus(Enum):
    """测验状态枚举"""
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"


@dataclass
class QuizProgress:
    """测验进度信息"""
    current_page: int = 1
    total_pages: int = 1
    questions_answered: int = 0
    total_questions: int = 0
    current_question: str = ""
    status: QuizStatus = QuizStatus.NOT_STARTED
    start_time: float = 0.0
    estimated_completion_time: float = 0.0


class QuizProcessor:
    """章节测验处理器类"""
    
    def __init__(self, browser: BrowserConnector, ocr_engine: OCREngine, 
                 ai_model: QwenLocalModel, answer_executor: AnswerExecutor):
        self.browser = browser
        self.ocr_engine = ocr_engine
        self.ai_model = ai_model
        self.answer_executor = answer_executor
        self.logger = logging.getLogger(__name__)
        
        # 测验状态
        self._quiz_in_progress = False
        self._current_quiz_url = ""
        self._progress = QuizProgress()
        
        # 统计信息
        self._stats = {
            "total_quizzes": 0,
            "completed_quizzes": 0,
            "failed_quizzes": 0,
            "total_questions": 0,
            "correct_answers": 0,
            "total_time": 0.0
        }
        
        # 配置参数
        self._page_load_timeout = 30
        self._question_processing_delay = 2.0
        self._max_retry_attempts = 3
        self._quiz_timeout = 3600  # 1小时
        
        # 页面元素选择器
        self._quiz_selectors = {
            "quiz_container": [
                ".quiz-container",
                ".exam-container", 
                ".test-container",
                "[class*='quiz']",
                "[class*='exam']",
                "[class*='test']"
            ],
            "next_page_button": [
                ".next-page",
                ".next-question",
                "[class*='next']",
                "button:contains('下一')",
                "button:contains('下一题')"
            ],
            "prev_page_button": [
                ".prev-page",
                ".previous-page", 
                "[class*='prev']",
                "button:contains('上一')"
            ],
            "quiz_title": [
                ".quiz-title",
                ".exam-title",
                "h1",
                "h2"
            ],
            "progress_indicator": [
                ".progress-bar",
                ".progress-indicator",
                "[class*='progress']"
            ],
            "submit_quiz_button": [
                ".submit-quiz",
                ".finish-quiz",
                "[class*='submit']",
                "button:contains('提交')"
            ]
        }
    
    def start_quiz_processing(self, quiz_url: str) -> bool:
        """
        开始处理章节测验
        
        Args:
            quiz_url: 测验页面URL
            
        Returns:
            bool: 是否成功开始
        """
        try:
            self.logger.info(f"开始处理章节测验: {quiz_url}")
            
            # 重置状态
            self._reset_quiz_state()
            self._current_quiz_url = quiz_url
            self._progress.start_time = time.time()
            self._progress.status = QuizStatus.IN_PROGRESS
            
            # 导航到测验页面
            if not self.browser.navigate_to(quiz_url, timeout=self._page_load_timeout):
                self.logger.error("导航到测验页面失败")
                return False
            
            # 等待页面加载
            if not self._wait_for_quiz_load():
                self.logger.error("测验页面加载失败")
                return False
            
            # 识别测验结构
            if not self._analyze_quiz_structure():
                self.logger.error("测验结构分析失败")
                return False
            
            self._quiz_in_progress = True
            self._stats["total_quizzes"] += 1
            
            # 开始处理测验
            return self._process_quiz_pages()
            
        except Exception as e:
            self.logger.error(f"开始处理测验失败: {e}")
            self._progress.status = QuizStatus.FAILED
            return False
    
    def _process_quiz_pages(self) -> bool:
        """处理测验的所有页面"""
        try:
            page_number = 1
            
            while self._quiz_in_progress:
                self.logger.info(f"处理第{page_number}页...")
                self._progress.current_page = page_number
                
                # 检查超时
                if self._check_quiz_timeout():
                    self.logger.warning("测验处理超时")
                    self._progress.status = QuizStatus.TIMEOUT
                    break
                
                # 处理当前页面的问题
                if not self._process_current_page():
                    self.logger.error(f"处理第{page_number}页失败")
                    # 尝试继续下一页
                
                # 检查是否完成
                if self._is_quiz_completed():
                    self.logger.info("测验已完成")
                    self._progress.status = QuizStatus.COMPLETED
                    break
                
                # 导航到下一页
                if not self._navigate_to_next_page():
                    self.logger.info("没有更多页面，测验完成")
                    self._progress.status = QuizStatus.COMPLETED
                    break
                
                page_number += 1
                
                # 页面间延迟
                time.sleep(self._question_processing_delay)
            
            # 提交测验
            if self._progress.status == QuizStatus.COMPLETED:
                return self._submit_quiz()
            
            return self._progress.status == QuizStatus.COMPLETED
            
        except Exception as e:
            self.logger.error(f"处理测验页面失败: {e}")
            self._progress.status = QuizStatus.FAILED
            return False
    
    def _process_current_page(self) -> bool:
        """处理当前页面的问题"""
        try:
            # 查找页面上的问题
            questions = self.answer_executor.find_questions_on_page()
            
            if not questions:
                self.logger.warning("当前页面未找到问题")
                return True  # 继续处理
            
            self.logger.info(f"当前页面找到{len(questions)}个问题")
            
            # 更新进度
            self._progress.total_questions += len(questions)
            
            # 处理每个问题
            for i, question in enumerate(questions):
                self._progress.current_question = question.question_text[:50]
                
                try:
                    self.logger.info(f"处理问题 {i+1}/{len(questions)}: {question.question_text[:30]}...")
                    
                    # 截取问题区域截图
                    question_screenshot = self._capture_question_screenshot(question)
                    
                    # 提取题目信息
                    question_info = self._extract_question_info(question, question_screenshot)
                    
                    if not question_info.question_text:
                        self.logger.warning("未能提取问题文本，跳过")
                        continue
                    
                    # 生成答案
                    answer_result = self._generate_answer_for_question(question_info)
                    
                    if not answer_result.answer:
                        self.logger.warning("未能生成答案，使用随机答案")
                        answer_result = self._get_random_answer(question_info)
                    
                    # 创建答案信息
                    answer_info = self._create_answer_info(answer_result, question_info)
                    
                    # 执行答题
                    if self.answer_executor.execute_answer(answer_info, question):
                        self._progress.questions_answered += 1
                        self._stats["correct_answers"] += 1
                        self.logger.info(f"问题 {i+1} 回答成功")
                    else:
                        self.logger.warning(f"问题 {i+1} 回答失败")
                    
                    # 问题间延迟
                    time.sleep(1.0)
                    
                except Exception as e:
                    self.logger.error(f"处理问题 {i+1} 失败: {e}")
                    continue
            
            return True
            
        except Exception as e:
            self.logger.error(f"处理当前页面失败: {e}")
            return False
    
    def _wait_for_quiz_load(self) -> bool:
        """等待测验页面加载"""
        try:
            # 等待测验容器出现
            for selector in self._quiz_selectors["quiz_container"]:
                try:
                    container = self.browser.find_element(By.CSS_SELECTOR, selector, timeout=10)
                    if container:
                        self.logger.info("测验容器已加载")
                        return True
                except Exception:
                    continue
            
            # 如果没有找到特定容器，等待页面基本加载
            return self.browser.is_page_loaded(timeout=10)
            
        except Exception as e:
            self.logger.error(f"等待测验加载失败: {e}")
            return False
    
    def _analyze_quiz_structure(self) -> bool:
        """分析测验结构"""
        try:
            # 查找进度指示器
            progress_elements = self._find_elements_by_selectors(
                self._quiz_selectors["progress_indicator"]
            )
            
            if progress_elements:
                # 从进度指示器获取总页数
                total_pages = self._extract_total_pages_from_progress(progress_elements[0])
                self._progress.total_pages = max(total_pages, 1)
            
            # 查找标题
            title_elements = self._find_elements_by_selectors(
                self._quiz_selectors["quiz_title"]
            )
            
            if title_elements:
                title_text = self._get_element_text(title_elements[0])
                self.logger.info(f"测验标题: {title_text}")
            
            self.logger.info(f"测验结构分析完成: 共{self._progress.total_pages}页")
            return True
            
        except Exception as e:
            self.logger.error(f"分析测验结构失败: {e}")
            return False
    
    def _capture_question_screenshot(self, question: QuestionElement) -> Optional[Any]:
        """截取问题截图"""
        try:
            # 这里可以实现截图逻辑
            # 为简化，返回None，实际应该返回截图
            return None
        except Exception as e:
            self.logger.debug(f"截图失败: {e}")
            return None
    
    def _extract_question_info(self, question: QuestionElement, screenshot: Optional[Any]) -> QuestionInfo:
        """提取题目信息"""
        try:
            # 使用OCR提取题目信息
            if screenshot is not None:
                question_info = self.ocr_engine.extract_question_from_popup(screenshot)
                if question_info.question_text:
                    return question_info
            
            # 如果没有截图或OCR失败，使用元素文本
            question_text = question.question_text
            
            # 尝试从选项中提取
            options = []
            if question.options:
                for option in question.options:
                    option_text = self._get_element_text(option)
                    if option_text:
                        options.append(option_text)
            
            return QuestionInfo(
                question_text=question_text,
                options=options,
                question_type=self._map_question_type(question.question_type),
                full_text=question_text
            )
            
        except Exception as e:
            self.logger.error(f"提取题目信息失败: {e}")
            return QuestionInfo()
    
    def _generate_answer_for_question(self, question_info: QuestionInfo) -> GenerationResult:
        """为问题生成答案"""
        try:
            if not self.ai_model.is_loaded():
                self.logger.warning("AI模型未加载，跳过答案生成")
                return GenerationResult(
                    answer="",
                    confidence=0.0,
                    processing_time=0.0,
                    tokens_generated=0,
                    model_name=""
                )
            
            return self.ai_model.generate_answer(
                question=question_info.question_text,
                options=question_info.options,
                question_type=question_info.question_type
            )
            
        except Exception as e:
            self.logger.error(f"生成答案失败: {e}")
            return self._get_random_answer(question_info)
    
    def _get_random_answer(self, question_info: QuestionInfo) -> GenerationResult:
        """获取随机答案（回退策略）"""
        try:
            if question_info.question_type == "judgment":
                answer = "正确"
            elif question_info.options:
                # 选择第一个选项
                answer = question_info.options[0] if question_info.options else "A"
            else:
                answer = "无法确定"
            
            return GenerationResult(
                answer=answer,
                confidence=0.1,
                processing_time=0.1,
                tokens_generated=1,
                model_name="random_fallback"
            )
            
        except Exception as e:
            self.logger.error(f"获取随机答案失败: {e}")
            return GenerationResult(
                answer="无法确定",
                confidence=0.0,
                processing_time=0.0,
                tokens_generated=0,
                model_name="error_fallback"
            )
    
    def _create_answer_info(self, answer_result: GenerationResult, question_info: QuestionInfo) -> Any:
        """创建答案信息对象"""
        from .answer_executor import AnswerInfo
        
        return AnswerInfo(
            question_type=self._map_question_type_to_executor(question_info.question_type),
            answer=answer_result.answer,
            confidence=answer_result.confidence,
            explanation=answer_result.full_response
        )
    
    def _navigate_to_next_page(self) -> bool:
        """导航到下一页"""
        try:
            # 查找下一页按钮
            next_buttons = self._find_elements_by_selectors(
                self._quiz_selectors["next_page_button"]
            )
            
            for button in next_buttons:
                if button.is_displayed() and button.is_enabled():
                    if self.browser.click_element(button, human_like=True):
                        self.logger.info("已导航到下一页")
                        time.sleep(2)  # 等待页面加载
                        return True
            
            return False  # 没有找到下一页按钮
            
        except Exception as e:
            self.logger.error(f"导航到下一页失败: {e}")
            return False
    
    def _is_quiz_completed(self) -> bool:
        """检查测验是否完成"""
        try:
            # 检查是否有完成指示
            if self._progress.current_page >= self._progress.total_pages:
                return True
            
            # 检查是否有结果页面
            if "result" in self.browser.get_current_url().lower():
                return True
            
            # 检查是否有完成消息
            page_text = self.browser.get_page_source().lower()
            completion_keywords = ['完成', '结束', 'congratulations', 'completed', 'finished']
            
            return any(keyword in page_text for keyword in completion_keywords)
            
        except Exception as e:
            self.logger.error(f"检查测验完成状态失败: {e}")
            return False
    
    def _submit_quiz(self) -> bool:
        """提交测验"""
        try:
            # 查找提交按钮
            submit_buttons = self._find_elements_by_selectors(
                self._quiz_selectors["submit_quiz_button"]
            )
            
            for button in submit_buttons:
                if button.is_displayed() and button.is_enabled():
                    if self.browser.click_element(button, human_like=True):
                        self.logger.info("测验已提交")
                        
                        # 等待结果页面
                        time.sleep(5)
                        
                        self._stats["completed_quizzes"] += 1
                        return True
            
            self.logger.warning("未找到提交按钮")
            return False
            
        except Exception as e:
            self.logger.error(f"提交测验失败: {e}")
            return False
    
    def _check_quiz_timeout(self) -> bool:
        """检查测验是否超时"""
        try:
            elapsed_time = time.time() - self._progress.start_time
            return elapsed_time > self._quiz_timeout
        except Exception:
            return False
    
    def _reset_quiz_state(self):
        """重置测验状态"""
        self._quiz_in_progress = False
        self._current_quiz_url = ""
        self._progress = QuizProgress()
    
    def _find_elements_by_selectors(self, selectors: List[str]) -> List[Any]:
        """通过选择器列表查找元素"""
        elements = []
        
        for selector in selectors:
            try:
                found_elements = self.browser.find_elements(By.CSS_SELECTOR, selector)
                elements.extend(found_elements)
                
                if elements:
                    break
                    
            except Exception as e:
                self.logger.debug(f"选择器查找失败: {selector}, 错误: {e}")
                continue
        
        return elements
    
    def _get_element_text(self, element) -> str:
        """获取元素文本"""
        try:
            return element.text.strip()
        except Exception:
            return ""
    
    def _extract_total_pages_from_progress(self, progress_element) -> int:
        """从进度指示器中提取总页数"""
        try:
            # 尝试从进度条或文本中提取页数信息
            text = self._get_element_text(progress_element)
            
            # 查找类似 "1/10" 或 "第1页，共10页" 的模式
            import re
            
            # 匹配 1/10 格式
            match1 = re.search(r'(\d+)\s*/\s*(\d+)', text)
            if match1:
                return int(match1.group(2))
            
            # 匹配 "共X页" 格式
            match2 = re.search(r'共\s*(\d+)\s*页', text)
            if match2:
                return int(match2.group(1))
            
            return 1  # 默认1页
            
        except Exception:
            return 1
    
    def _map_question_type(self, q_type: QuestionType) -> str:
        """映射问题类型"""
        mapping = {
            QuestionType.SINGLE_CHOICE: "single_choice",
            QuestionType.MULTIPLE_CHOICE: "multiple_choice", 
            QuestionType.JUDGMENT: "judgment",
            QuestionType.FILL_BLANK: "fill_blank",
            QuestionType.UNKNOWN: "unknown"
        }
        return mapping.get(q_type, "unknown")
    
    def _map_question_type_to_executor(self, q_type: str) -> QuestionType:
        """映射问题类型到执行器类型"""
        mapping = {
            "single_choice": QuestionType.SINGLE_CHOICE,
            "multiple_choice": QuestionType.MULTIPLE_CHOICE,
            "judgment": QuestionType.JUDGMENT,
            "fill_blank": QuestionType.FILL_BLANK,
            "unknown": QuestionType.UNKNOWN
        }
        return mapping.get(q_type, QuestionType.UNKNOWN)
    
    def get_progress(self) -> QuizProgress:
        """获取当前进度"""
        return self._progress
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return self._stats.copy()
    
    def stop_quiz_processing(self):
        """停止测验处理"""
        self._quiz_in_progress = False
        self.logger.info("测验处理已停止")
    
    def is_quiz_in_progress(self) -> bool:
        """检查测验是否正在进行"""
        return self._quiz_in_progress