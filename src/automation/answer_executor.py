# -*- coding: utf-8 -*-
"""
自动化答题执行器
将AI生成的答案自动填入网页表单并提交
"""

import time
import logging
import random
import re
from typing import Optional, List, Dict, Any, Union, Tuple
from enum import Enum
from dataclasses import dataclass

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException, NoSuchElementException, 
    ElementNotInteractableException, StaleElementReferenceException
)

from ..core.exceptions import AutomationException
from ..core.config_manager import AutomationConfig


class QuestionType(Enum):
    """问题类型枚举"""
    SINGLE_CHOICE = "single_choice"      # 单选题
    MULTIPLE_CHOICE = "multiple_choice"  # 多选题
    JUDGMENT = "judgment"                # 判断题
    FILL_BLANK = "fill_blank"            # 填空题
    UNKNOWN = "unknown"                  # 未知类型


@dataclass
class AnswerInfo:
    """答案信息"""
    question_type: QuestionType
    answer: Union[str, List[str]]  # 答案内容
    confidence: float = 0.0        # 置信度
    explanation: str = ""          # 解释


@dataclass
class QuestionElement:
    """问题元素信息"""
    question_text: str
    element: Any                   # Selenium元素
    question_type: QuestionType
    options: List[Any] = None      # 选项元素列表
    input_elements: List[Any] = None  # 输入框元素列表


class AnswerExecutor:
    """答题执行器类"""
    
    def __init__(self, browser_connector, config: AutomationConfig):
        self.browser = browser_connector
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # 答题状态
        self._current_question: Optional[QuestionElement] = None
        self._answered_questions: List[str] = []
        self._success_count = 0
        self._failure_count = 0
        
        # 元素选择器
        self._selectors = {
            "question_container": [
                ".question-container",
                ".exam-question",
                ".question-box",
                "[class*='question']",
                "div[id*='question']"
            ],
            "option_elements": [
                "input[type='radio']",
                "input[type='checkbox']", 
                ".option input",
                "[class*='option'] input",
                "label"
            ],
            "input_fields": [
                "input[type='text']",
                "textarea",
                "[class*='input']",
                "[class*='blank']"
            ],
            "submit_buttons": [
                "button[type='submit']",
                ".submit-btn",
                "[class*='submit']",
                "[class*='save']",
                "[class*='next']"
            ],
            "confirm_buttons": [
                ".confirm-btn",
                "[class*='confirm']",
                "[class*='yes']",
                "[class*='ok']"
            ]
        }
    
    def execute_answer(self, answer_info: AnswerInfo, question_element: QuestionElement) -> bool:
        """
        执行答题操作
        
        Args:
            answer_info: 答案信息
            question_element: 问题元素
            
        Returns:
            bool: 答题是否成功
        """
        try:
            self.logger.info(f"开始执行答题: 类型={answer_info.question_type}, 答案={answer_info.answer}")
            
            self._current_question = question_element
            
            # 根据问题类型执行不同的答题操作
            if answer_info.question_type == QuestionType.SINGLE_CHOICE:
                success = self._execute_single_choice(answer_info.answer, question_element)
            elif answer_info.question_type == QuestionType.MULTIPLE_CHOICE:
                success = self._execute_multiple_choice(answer_info.answer, question_element)
            elif answer_info.question_type == QuestionType.JUDGMENT:
                success = self._execute_judgment(answer_info.answer, question_element)
            elif answer_info.question_type == QuestionType.FILL_BLANK:
                success = self._execute_fill_blank(answer_info.answer, question_element)
            else:
                success = self._execute_unknown_type(answer_info.answer, question_element)
            
            # 更新统计
            if success:
                self._success_count += 1
                self._answered_questions.append(question_element.question_text[:50])
                self.logger.info("答题成功")
            else:
                self._failure_count += 1
                self.logger.warning("答题失败")
            
            return success
            
        except Exception as e:
            self.logger.error(f"执行答题失败: {e}")
            self._failure_count += 1
            return False
    
    def _execute_single_choice(self, answer: str, question_element: QuestionElement) -> bool:
        """执行单选题答题"""
        try:
            if not question_element.options:
                self.logger.error("未找到单选题选项")
                return False
            
            # 查找匹配的选项
            target_option = self._find_matching_option(answer, question_element.options)
            
            if target_option is None:
                self.logger.warning(f"未找到匹配的选项: {answer}")
                # 使用回退策略：选择第一个选项
                if question_element.options:
                    target_option = question_element.options[0]
                    self.logger.info("使用回退策略：选择第一个选项")
                else:
                    return False
            
            # 点击选项
            return self._click_option_element(target_option)
            
        except Exception as e:
            self.logger.error(f"单选题答题失败: {e}")
            return False
    
    def _execute_multiple_choice(self, answer: Union[str, List[str]], question_element: QuestionElement) -> bool:
        """执行多选题答题"""
        try:
            if not question_element.options:
                self.logger.error("未找到多选题选项")
                return False
            
            # 确保答案是列表
            if isinstance(answer, str):
                answers = [answer]
            else:
                answers = answer
            
            success_count = 0
            for ans in answers:
                target_option = self._find_matching_option(ans, question_element.options)
                if target_option and self._click_option_element(target_option):
                    success_count += 1
                    self._human_like_delay(0.5, 1.0)  # 多选题之间稍作等待
            
            return success_count > 0
            
        except Exception as e:
            self.logger.error(f"多选题答题失败: {e}")
            return False
    
    def _execute_judgment(self, answer: str, question_element: QuestionElement) -> bool:
        """执行判断题答题"""
        try:
            if not question_element.options:
                self.logger.error("未找到判断题选项")
                return False
            
            # 判断答案类型
            answer_lower = str(answer).lower()
            is_correct = any(word in answer_lower for word in ['正确', '对', 'true', 'yes', 'right'])
            is_incorrect = any(word in answer_lower for word in ['错误', '错', 'false', 'no', 'wrong'])
            
            # 查找对应的选项
            target_option = None
            for option in question_element.options:
                option_text = self._get_element_text(option).lower()
                
                if is_correct and any(word in option_text for word in ['正确', '对', 'true', 'yes']):
                    target_option = option
                    break
                elif is_incorrect and any(word in option_text for word in ['错误', '错', 'false', 'no']):
                    target_option = option
                    break
            
            # 如果找不到匹配，选择第一个选项作为回退
            if target_option is None and question_element.options:
                target_option = question_element.options[0]
                self.logger.info("使用回退策略：选择第一个选项")
            
            if target_option:
                return self._click_option_element(target_option)
            
            return False
            
        except Exception as e:
            self.logger.error(f"判断题答题失败: {e}")
            return False
    
    def _execute_fill_blank(self, answer: str, question_element: QuestionElement) -> bool:
        """执行填空题答题"""
        try:
            if not question_element.input_elements:
                self.logger.error("未找到填空题输入框")
                return False
            
            success_count = 0
            for input_element in question_element.input_elements:
                if self._input_text_to_element(input_element, str(answer)):
                    success_count += 1
                    self._human_like_delay(0.3, 0.8)  # 多个输入框之间稍作等待
            
            return success_count > 0
            
        except Exception as e:
            self.logger.error(f"填空题答题失败: {e}")
            return False
    
    def _execute_unknown_type(self, answer: str, question_element: QuestionElement) -> bool:
        """执行未知类型答题（回退策略）"""
        try:
            self.logger.warning(f"未知问题类型，使用通用策略")
            
            # 尝试找到可交互元素
            if question_element.options:
                return self._execute_single_choice(answer, question_element)
            elif question_element.input_elements:
                return self._execute_fill_blank(answer, question_element)
            else:
                self.logger.error("未找到可交互元素")
                return False
                
        except Exception as e:
            self.logger.error(f"未知类型答题失败: {e}")
            return False
    
    def find_questions_on_page(self) -> List[QuestionElement]:
        """
        查找页面上的所有问题
        
        Returns:
            QuestionElement列表
        """
        try:
            questions = []
            
            # 查找问题容器
            question_containers = self._find_elements_by_selectors(
                self._selectors["question_container"]
            )
            
            self.logger.info(f"找到{len(question_containers)}个问题容器")
            
            for container in question_containers:
                try:
                    # 提取问题文本
                    question_text = self._get_element_text(container)
                    
                    if not question_text:
                        continue
                    
                    # 确定问题类型
                    question_type = self._determine_question_type(container)
                    
                    # 查找选项
                    options = self._find_options_for_container(container, question_type)
                    
                    # 查找输入框
                    input_elements = self._find_input_elements_for_container(container)
                    
                    # 创建问题元素
                    question_element = QuestionElement(
                        question_text=question_text,
                        element=container,
                        question_type=question_type,
                        options=options,
                        input_elements=input_elements
                    )
                    
                    questions.append(question_element)
                    
                except Exception as e:
                    self.logger.warning(f"处理问题容器失败: {e}")
                    continue
            
            self.logger.info(f"成功解析{len(questions)}个问题")
            return questions
            
        except Exception as e:
            self.logger.error(f"查找问题失败: {e}")
            return []
    
    def submit_current_answer(self) -> bool:
        """
        提交当前答案
        
        Returns:
            bool: 提交是否成功
        """
        try:
            # 查找提交按钮
            submit_button = self._find_submit_button()
            
            if submit_button is None:
                self.logger.error("未找到提交按钮")
                return False
            
            # 点击提交按钮
            if self.browser.click_element(submit_button, human_like=True):
                self.logger.info("答案已提交")
                
                # 等待提交完成
                time.sleep(2)
                
                # 处理可能的确认对话框
                self._handle_submit_confirmation()
                
                return True
            else:
                self.logger.error("提交按钮点击失败")
                return False
                
        except Exception as e:
            self.logger.error(f"提交答案失败: {e}")
            return False
    
    def _find_matching_option(self, answer_text: str, options: List[Any]) -> Optional[Any]:
        """查找与答案匹配的选项"""
        try:
            answer_lower = answer_text.lower()
            
            best_match = None
            best_score = 0
            
            for option in options:
                option_text = self._get_element_text(option).lower()
                
                # 计算匹配分数
                score = self._calculate_text_similarity(answer_lower, option_text)
                
                # 检查是否包含关键信息
                if any(word in option_text for word in answer_lower.split()):
                    score += 0.3
                
                if score > best_score:
                    best_score = score
                    best_match = option
            
            # 如果匹配度太低，返回None
            if best_score < 0.3:
                return None
            
            return best_match
            
        except Exception as e:
            self.logger.error(f"查找匹配选项失败: {e}")
            return None
    
    def _click_option_element(self, element) -> bool:
        """点击选项元素"""
        try:
            # 确保元素在视图中
            self.browser.scroll_to_element(element)
            
            # 等待元素可点击
            WebDriverWait(self.browser.driver, 10).until(
                EC.element_to_be_clickable(element)
            )
            
            # 点击元素
            if self.browser.click_element(element, human_like=True):
                self._human_like_delay(0.5, 1.5)  # 点击后稍作等待
                return True
            else:
                return False
                
        except Exception as e:
            self.logger.error(f"点击选项失败: {e}")
            return False
    
    def _input_text_to_element(self, element, text: str) -> bool:
        """向输入框输入文本"""
        try:
            # 清空输入框
            element.clear()
            
            # 输入文本
            if self.browser.input_text(element, text, human_like=True):
                self._human_like_delay(0.3, 0.8)
                return True
            else:
                return False
                
        except Exception as e:
            self.logger.error(f"输入文本失败: {e}")
            return False
    
    def _find_elements_by_selectors(self, selectors: List[str]) -> List[Any]:
        """通过选择器列表查找元素"""
        elements = []
        
        for selector in selectors:
            try:
                found_elements = self.browser.find_elements(By.CSS_SELECTOR, selector)
                elements.extend(found_elements)
                
                if elements:  # 找到元素就停止
                    break
                    
            except Exception as e:
                self.logger.debug(f"选择器查找失败: {selector}, 错误: {e}")
                continue
        
        return elements
    
    def _get_element_text(self, element) -> str:
        """获取元素文本"""
        try:
            text = element.text
            if not text:
                # 尝试获取value属性
                text = element.get_attribute("value") or ""
            
            return text.strip()
        except Exception:
            return ""
    
    def _determine_question_type(self, container) -> QuestionType:
        """确定问题类型"""
        try:
            # 查找选项元素
            option_elements = container.find_elements(By.CSS_SELECTOR, 
                "input[type='radio'], input[type='checkbox']")
            
            # 查找输入框
            input_elements = container.find_elements(By.CSS_SELECTOR, 
                "input[type='text'], textarea")
            
            # 根据元素类型判断
            if input_elements:
                return QuestionType.FILL_BLANK
            
            radio_count = len(container.find_elements(By.CSS_SELECTOR, "input[type='radio']"))
            checkbox_count = len(container.find_elements(By.CSS_SELECTOR, "input[type='checkbox']"))
            
            if radio_count == 2:
                # 可能是判断题
                return QuestionType.JUDGMENT
            elif radio_count > 2:
                return QuestionType.SINGLE_CHOICE
            elif checkbox_count > 0:
                return QuestionType.MULTIPLE_CHOICE
            else:
                return QuestionType.UNKNOWN
                
        except Exception as e:
            self.logger.error(f"确定问题类型失败: {e}")
            return QuestionType.UNKNOWN
    
    def _find_options_for_container(self, container, question_type: QuestionType) -> List[Any]:
        """查找容器中的选项"""
        try:
            if question_type == QuestionType.SINGLE_CHOICE:
                return container.find_elements(By.CSS_SELECTOR, "input[type='radio']")
            elif question_type == QuestionType.MULTIPLE_CHOICE:
                return container.find_elements(By.CSS_SELECTOR, "input[type='checkbox']")
            elif question_type == QuestionType.JUDGMENT:
                return container.find_elements(By.CSS_SELECTOR, "input[type='radio'], label")
            else:
                return container.find_elements(By.CSS_SELECTOR, 
                    "input[type='radio'], input[type='checkbox'], label")
        except Exception:
            return []
    
    def _find_input_elements_for_container(self, container) -> List[Any]:
        """查找容器中的输入框"""
        try:
            return container.find_elements(By.CSS_SELECTOR, 
                "input[type='text'], textarea, [class*='input'], [class*='blank']")
        except Exception:
            return []
    
    def _find_submit_button(self) -> Optional[Any]:
        """查找提交按钮"""
        try:
            buttons = self._find_elements_by_selectors(self._selectors["submit_buttons"])
            
            for button in buttons:
                button_text = self._get_element_text(button).lower()
                if any(word in button_text for word in ['提交', '保存', '下一', 'submit', 'save', 'next']):
                    return button
            
            # 如果没找到，返回第一个可用的按钮
            return buttons[0] if buttons else None
            
        except Exception as e:
            self.logger.error(f"查找提交按钮失败: {e}")
            return None
    
    def _handle_submit_confirmation(self):
        """处理提交确认"""
        try:
            # 查找确认按钮
            confirm_buttons = self._find_elements_by_selectors(self._selectors["confirm_buttons"])
            
            for button in confirm_buttons:
                if button.is_displayed() and button.is_enabled():
                    self.browser.click_element(button, human_like=True)
                    self.logger.info("已确认提交")
                    break
                    
        except Exception as e:
            self.logger.debug(f"处理提交确认时出错: {e}")
    
    def _calculate_text_similarity(self, text1: str, text2: str) -> float:
        """计算文本相似度"""
        try:
            # 简单的相似度计算
            words1 = set(text1.split())
            words2 = set(text2.split())
            
            if not words1 and not words2:
                return 1.0
            
            intersection = words1.intersection(words2)
            union = words1.union(words2)
            
            return len(intersection) / len(union) if union else 0.0
            
        except Exception:
            return 0.0
    
    def _human_like_delay(self, min_delay: float = None, max_delay: float = None):
        """模拟人类操作的随机延迟"""
        if min_delay is None:
            min_delay = self.config.operation_delay[0]
        if max_delay is None:
            max_delay = self.config.operation_delay[1]
        
        delay = random.uniform(min_delay, max_delay)
        time.sleep(delay)
    
    def get_execution_stats(self) -> Dict[str, Any]:
        """获取执行统计"""
        return {
            "success_count": self._success_count,
            "failure_count": self._failure_count,
            "total_count": self._success_count + self._failure_count,
            "success_rate": self._success_count / (self._success_count + self._failure_count) if (self._success_count + self._failure_count) > 0 else 0,
            "answered_questions": len(self._answered_questions),
            "answered_question_texts": self._answered_questions
        }
    
    def reset_stats(self):
        """重置统计信息"""
        self._success_count = 0
        self._failure_count = 0
        self._answered_questions.clear()
        self.logger.info("执行统计已重置")
    
    def wait_for_page_load(self, timeout: int = 10) -> bool:
        """等待页面加载完成"""
        try:
            return self.browser.is_page_loaded(timeout)
        except Exception as e:
            self.logger.error(f"等待页面加载失败: {e}")
            return False