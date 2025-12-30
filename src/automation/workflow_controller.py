# -*- coding: utf-8 -*-
"""
工作流控制器
协调各个模块的工作，实现完整的自动化流程
"""

import time
import logging
import threading
from typing import Optional, List, Dict, Any, Callable
from dataclasses import dataclass
from enum import Enum
import queue
import os
import cv2
from difflib import SequenceMatcher

import json
from ..core.config_manager import ConfigManager
from ..core.exceptions import QizhenException
from ..core.logger_setup import get_logger
from .browser_connector import BrowserConnector
from .video_monitor import VideoMonitor, VideoState
from .popup_detector import PopupDetector, PopupInfo, PopupType
from .ocr_engine import OCREngine, QuestionInfo
from .answer_executor import AnswerExecutor, AnswerInfo, QuestionType, QuestionElement
from .quiz_processor import QuizProcessor, QuizStatus
from .chaoxing_adapter import ChaoxingAdapter
from .login_manager import LoginManager
from ..ai.qwen_local_model import QwenLocalModel, GenerationResult


class AutomationMode(Enum):
    """自动化模式"""
    VIDEO_ONLY = "video_only"              # 仅视频播放
    QUIZ_ONLY = "quiz_only"                # 仅答题
    FULL_AUTO = "full_auto"                # 完全自动化
    MANUAL = "manual"                      # 手动模式


class WorkflowState(Enum):
    """工作流状态"""
    IDLE = "idle"
    STARTING = "starting"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPING = "stopping"
    STOPPED = "stopped"
    ERROR = "error"


@dataclass
class AutomationStats:
    """自动化统计信息"""
    start_time: float = 0.0
    total_runtime: float = 0.0
    videos_watched: int = 0
    questions_answered: int = 0
    quizzes_completed: int = 0
    errors_encountered: int = 0
    current_task: str = ""


class WorkflowController:
    """工作流控制器类"""
    
    def __init__(self, config_manager: ConfigManager):
        self.config = config_manager
        self.logger = get_logger(__name__)
        
        # 核心组件
        self.browser: Optional[BrowserConnector] = None
        self.video_monitor: Optional[VideoMonitor] = None
        self.popup_detector: Optional[PopupDetector] = None
        self.ocr_engine: Optional[OCREngine] = None
        self.ai_model: Optional[QwenLocalModel] = None
        self.answer_executor: Optional[AnswerExecutor] = None
        self.quiz_processor: Optional[QuizProcessor] = None
        self.chaoxing_adapter: Optional[ChaoxingAdapter] = None
        self.login_manager: Optional[LoginManager] = None
        
        # 状态管理
        self._state = WorkflowState.IDLE
        self._automation_mode = AutomationMode.FULL_AUTO
        self._current_url: Optional[str] = None
        self._stop_event = threading.Event()
        self._pause_event = threading.Event()
        
        # 统计信息
        self._stats = AutomationStats()
        
        # 事件队列
        self._event_queue = queue.Queue()
        self._event_callbacks: Dict[str, List[Callable]] = {
            "video_start": [],
            "video_end": [],
            "popup_detected": [],
            "question_answered": [],
            "quiz_completed": [],
            "error_occurred": [],
            "state_changed": []
        }
        
        # 工作线程
        self._main_thread: Optional[threading.Thread] = None
        self._event_thread: Optional[threading.Thread] = None
        
        self.logger.info("工作流控制器初始化完成")
    
    def initialize_components(self) -> bool:
        """
        初始化所有组件
        
        Returns:
            bool: 是否成功初始化
        """
        try:
            self.logger.info("开始初始化组件...")
            self._state = WorkflowState.STARTING
            
            # 1. 初始化浏览器
            self.logger.info("初始化浏览器...")
            self.browser = BrowserConnector(self.config.get_browser_config())
            if not self.browser.connect():
                raise QizhenException("浏览器连接失败")
            
            # 2. 初始化视频监视器
            self.logger.info("初始化视频监视器...")
            self.video_monitor = VideoMonitor(self.browser, self.config.get_monitoring_config())
            self._setup_video_callbacks()
            
            # 3. 初始化弹窗探测器
            self.logger.info("初始化弹窗探测器...")
            self.popup_detector = PopupDetector(self.config.get_vision_config())
            self._setup_popup_callbacks()
            
            # 4. 初始化OCR引擎
            self.logger.info("初始化OCR引擎...")
            self.ocr_engine = OCREngine(self.config.get_ocr_config())
            
            # 5. 异步初始化AI模型（不阻塞启动）
            self.logger.info("初始化AI模型（后台加载）...")
            self.ai_model = QwenLocalModel(self.config.get_ai_config())
            # 在后台线程加载模型，不阻塞主流程
            model_load_thread = threading.Thread(target=self._load_model_async, daemon=True)
            model_load_thread.start()
            
            # 6. 初始化答题执行器
            self.logger.info("初始化答题执行器...")
            self.answer_executor = AnswerExecutor(self.browser, self.config.get_automation_config())
            
            # 7. 初始化测验处理器
            self.logger.info("初始化测验处理器...")
            self.quiz_processor = QuizProcessor(
                self.browser, self.ocr_engine, self.ai_model, self.answer_executor
            )
            
            # 8. 初始化超星学习通适配器
            self.logger.info("初始化超星学习通适配器...")
            self.chaoxing_adapter = ChaoxingAdapter(self.browser)
            
            # 9. 初始化登录管理器
            self.logger.info("初始化登录管理器...")
            self.login_manager = LoginManager(self.browser)
            
            self._state = WorkflowState.IDLE
            self.logger.info("所有组件初始化完成")
            return True
            
        except Exception as e:
            self.logger.error(f"组件初始化失败: {e}")
            self._state = WorkflowState.ERROR
            return False
    
    def _load_model_async(self):
        """后台异步加载AI模型，不阻塞主线程
        
        所有异常都被捕获，不会导致应用崩溃。
        """
        try:
            self.logger.info("后台线程：开始加载AI模型...")
            if not self.ai_model:
                self.logger.warning("后台线程：AI模型实例未初始化")
                return
            
            try:
                success = self.ai_model.load_model()
                if success:
                    self.logger.info("后台线程：AI模型加载完成")
                else:
                    self.logger.warning("后台线程：AI模型加载失败，后续使用回退模式")
            except Exception as inner_e:
                self.logger.error(f"后台线程：模型加载异常: {inner_e}")
                import traceback
                self.logger.debug(f"后台线程堆栈: {traceback.format_exc()}")
                
        except Exception as e:
            self.logger.error(f"后台线程：未捕获异常: {e}")
            import traceback
            self.logger.debug(f"后台线程堆栈: {traceback.format_exc()}")
    
    def start_automation(self, target_url: str, mode: AutomationMode = AutomationMode.FULL_AUTO,
                        username: Optional[str] = None, password: Optional[str] = None,
                        auto_login: bool = True, single_task: bool = False) -> bool:
        """
        开始自动化流程
        
        Args:
            target_url: 目标URL
            mode: 自动化模式
            username: 用户名（可选，用于自动登录）
            password: 密码（可选，用于自动登录）
            auto_login: 是否自动尝试登录
            
        Returns:
            bool: 是否成功启动
        """
        try:
            # #region agent log
            try:
                with open(r"d:\启真\qizhen-auto-learner\.cursor\debug.log", "a", encoding="utf-8") as _f:
                    _f.write(json.dumps({
                        "sessionId": "debug-session",
                        "runId": "pre-fix",
                        "hypothesisId": "H1",
                        "location": "workflow_controller.py:start_automation:entry",
                        "message": "start_automation called",
                        "data": {
                            "target_url": target_url,
                            "mode": mode.value if isinstance(mode, AutomationMode) else str(mode),
                            "auto_login": auto_login,
                            "has_username": bool(username),
                            "has_password": bool(password)
                        },
                        "timestamp": time.time()
                    }) + "\n")
            except Exception:
                pass
            # #endregion agent log
            if self._state in [WorkflowState.RUNNING, WorkflowState.STARTING]:
                self.logger.warning("自动化已在运行中")
                return False
            
            self.logger.info(f"开始自动化流程: URL={target_url}, 模式={mode}")
            
            self._current_url = target_url
            self._automation_mode = mode
            # 单任务模式（用于队列执行）：在任务完成后自动停止
            self._single_task_mode = single_task
            self._state = WorkflowState.STARTING
            self._stop_event.clear()
            self._pause_event.clear()
            
            # 检查并确保登录
            if auto_login and self.login_manager:
                self.logger.info("检查登录状态...")
                login_ok = self.login_manager.ensure_logged_in(
                    username=username,
                    password=password,
                    use_cookie=True,
                    manual_fallback=True
                )
                # #region agent log
                try:
                    with open(r"d:\启真\qizhen-auto-learner\.cursor\debug.log", "a", encoding="utf-8") as _f:
                        _f.write(json.dumps({
                            "sessionId": "debug-session",
                            "runId": "pre-fix",
                            "hypothesisId": "H2",
                            "location": "workflow_controller.py:start_automation:login",
                            "message": "login result",
                            "data": {
                                "login_ok": login_ok
                            },
                            "timestamp": time.time()
                        }) + "\n")
                except Exception:
                    pass
                # #endregion agent log
                if not login_ok:
                    self.logger.error("登录失败，无法继续自动化")
                    self._state = WorkflowState.ERROR
                    return False
            
            # 导航到目标页面
            nav_success = self.browser.navigate_to(target_url) if self.browser else False
            # #region agent log
            try:
                with open(r"d:\启真\qizhen-auto-learner\.cursor\debug.log", "a", encoding="utf-8") as _f:
                    _f.write(json.dumps({
                        "sessionId": "debug-session",
                        "runId": "pre-fix",
                        "hypothesisId": "H3",
                        "location": "workflow_controller.py:start_automation:navigate",
                        "message": "navigate result",
                        "data": {
                            "nav_success": nav_success,
                            "has_browser": bool(self.browser)
                        },
                        "timestamp": time.time()
                    }) + "\n")
            except Exception:
                pass
            # #endregion agent log
            if not nav_success:
                raise QizhenException("导航到目标页面失败")
            
            # 启动组件
            self._start_components()
            
            # 启动工作线程
            self._start_work_threads()
            
            self._state = WorkflowState.RUNNING
            self._stats.start_time = time.time()
            self._stats.current_task = "自动化流程运行中"
            
            self.logger.info("自动化流程已启动")
            return True
            
        except Exception as e:
            self.logger.error(f"启动自动化失败: {e}")
            self._state = WorkflowState.ERROR
            return False
    
    def pause_automation(self) -> bool:
        """暂停自动化"""
        try:
            if self._state != WorkflowState.RUNNING:
                return False
            
            self._state = WorkflowState.PAUSED
            self._pause_event.set()
            self.logger.info("自动化已暂停")
            return True
            
        except Exception as e:
            self.logger.error(f"暂停自动化失败: {e}")
            return False
    
    def resume_automation(self) -> bool:
        """恢复自动化"""
        try:
            if self._state != WorkflowState.PAUSED:
                return False
            
            self._state = WorkflowState.RUNNING
            self._pause_event.clear()
            self.logger.info("自动化已恢复")
            return True
            
        except Exception as e:
            self.logger.error(f"恢复自动化失败: {e}")
            return False
    
    def stop_automation(self) -> bool:
        """停止自动化"""
        try:
            self.logger.info("正在停止自动化流程...")
            
            self._state = WorkflowState.STOPPING
            self._stop_event.set()
            self._pause_event.set()  # 确保暂停状态也被清除
            
            # 停止组件
            self._stop_components()
            
            # 等待工作线程结束
            self._wait_for_threads()
            
            # 更新统计
            self._stats.total_runtime = time.time() - self._stats.start_time
            
            self._state = WorkflowState.STOPPED
            self.logger.info("自动化流程已停止")
            return True
            
        except Exception as e:
            self.logger.error(f"停止自动化失败: {e}")
            return False
    
    def _start_components(self):
        """启动各个组件"""
        try:
            # 启动视频监视器
            if self._automation_mode in [AutomationMode.VIDEO_ONLY, AutomationMode.FULL_AUTO]:
                if self.video_monitor:
                    self.video_monitor.start_monitoring()
            
            # 启动弹窗探测器
            if self._automation_mode in [AutomationMode.QUIZ_ONLY, AutomationMode.FULL_AUTO]:
                if self.popup_detector:
                    self.popup_detector.start_detection()
            
        except Exception as e:
            self.logger.error(f"启动组件失败: {e}")
            raise
    
    def _stop_components(self):
        """停止各个组件"""
        try:
            if self.video_monitor:
                self.video_monitor.stop_monitoring()
            
            if self.popup_detector:
                self.popup_detector.stop_detection()
            
            if self.quiz_processor:
                self.quiz_processor.stop_quiz_processing()
                
        except Exception as e:
            self.logger.error(f"停止组件失败: {e}")
    
    def _start_work_threads(self):
        """启动工作线程"""
        try:
            # 主工作线程
            self._main_thread = threading.Thread(
                target=self._main_work_loop,
                name="MainWorker",
                daemon=True
            )
            self._main_thread.start()
            
            # 事件处理线程
            self._event_thread = threading.Thread(
                target=self._event_processing_loop,
                name="EventProcessor",
                daemon=True
            )
            self._event_thread.start()
            
        except Exception as e:
            self.logger.error(f"启动工作线程失败: {e}")
            raise
    
    def _wait_for_threads(self):
        """等待工作线程结束"""
        try:
            if self._main_thread and self._main_thread.is_alive():
                self._main_thread.join(timeout=10)
            
            if self._event_thread and self._event_thread.is_alive():
                self._event_thread.join(timeout=5)
                
        except Exception as e:
            self.logger.error(f"等待线程结束失败: {e}")
    
    def _main_work_loop(self):
        """主工作循环"""
        self.logger.info("主工作循环已启动")
        
        while not self._stop_event.is_set():
            try:
                # 检查暂停状态
                if self._pause_event.is_set():
                    time.sleep(1)
                    continue
                
                # 执行主工作流程
                self._execute_main_workflow()
                
                # 短暂休眠避免CPU占用过高
                time.sleep(0.5)
                
            except Exception as e:
                self.logger.error(f"主工作循环错误: {e}")
                self._add_event("error_occurred", e)
                time.sleep(5)  # 出错后等待更长时间
        
        self.logger.info("主工作循环已结束")
    
    def _event_processing_loop(self):
        """事件处理循环"""
        self.logger.info("事件处理循环已启动")
        
        while not self._stop_event.is_set():
            try:
                # 获取事件
                try:
                    event_type, event_data = self._event_queue.get(timeout=1)
                    self._process_event(event_type, event_data)
                except queue.Empty:
                    continue
                    
            except Exception as e:
                self.logger.error(f"事件处理循环错误: {e}")
                time.sleep(1)
        
        self.logger.info("事件处理循环已结束")
    
    def _execute_main_workflow(self):
        """执行主工作流程"""
        try:
            if not self.browser:
                self.logger.warning("浏览器未初始化，跳过工作流程")
                return
            
            current_url = self.browser.get_current_url()
            
            # 使用超星学习通适配器检测页面类型
            if self.chaoxing_adapter:
                page_type = self.chaoxing_adapter.detect_page_type(current_url)
                self.logger.debug(f"检测到页面类型: {page_type}")
                
                if page_type == "video_play":
                    if self._automation_mode in [AutomationMode.VIDEO_ONLY, AutomationMode.FULL_AUTO]:
                        self._handle_chaoxing_video_page()
                elif page_type == "quiz_page":
                    if self._automation_mode in [AutomationMode.QUIZ_ONLY, AutomationMode.FULL_AUTO]:
                        self._handle_chaoxing_quiz_page()
                elif page_type == "course_study":
                    if self._automation_mode == AutomationMode.FULL_AUTO:
                        self._handle_chaoxing_course_page()
                else:
                    # 通用处理逻辑（向后兼容）
                    if "video" in current_url.lower() or "play" in current_url.lower():
                        if self._automation_mode in [AutomationMode.VIDEO_ONLY, AutomationMode.FULL_AUTO]:
                            self._handle_video_page()
                    elif "quiz" in current_url.lower() or "exam" in current_url.lower() or "test" in current_url.lower():
                        if self._automation_mode in [AutomationMode.QUIZ_ONLY, AutomationMode.FULL_AUTO]:
                            self._handle_quiz_page()
                    else:
                        if self._automation_mode == AutomationMode.FULL_AUTO:
                            self._check_for_popups()
            else:
                # 没有适配器时使用通用逻辑
                if "video" in current_url.lower() or "play" in current_url.lower():
                    if self._automation_mode in [AutomationMode.VIDEO_ONLY, AutomationMode.FULL_AUTO]:
                        self._handle_video_page()
                elif "quiz" in current_url.lower() or "exam" in current_url.lower() or "test" in current_url.lower():
                    if self._automation_mode in [AutomationMode.QUIZ_ONLY, AutomationMode.FULL_AUTO]:
                        self._handle_quiz_page()
                else:
                    if self._automation_mode == AutomationMode.FULL_AUTO:
                        self._check_for_popups()
            
        except Exception as e:
            self.logger.error(f"主工作流程执行失败: {e}")
            raise
    
    def _handle_video_page(self):
        """处理视频页面"""
        try:
            self._stats.current_task = "处理视频页面"
            
            # 检查视频状态
            if self.video_monitor:
                status = self.video_monitor.get_current_status()
                
                if status and status.state == VideoState.PAUSED:
                    self.logger.info("视频已暂停，尝试继续播放")
                    self.video_monitor.play_video()
                
                elif status and status.state == VideoState.ENDED:
                    self.logger.info("视频播放完成")
                    self._stats.videos_watched += 1
                    # 如果处于单任务模式，任务完成后停止自动化以便队列继续
                    if getattr(self, '_single_task_mode', False):
                        self.logger.info("单任务模式：视频完成，停止自动化以继续下一个任务")
                        try:
                            self.stop_automation()
                        except Exception as e:
                            self.logger.warning(f"停止自动化失败: {e}")
                    
        except Exception as e:
            self.logger.error(f"处理视频页面失败: {e}")
    
    def _handle_quiz_page(self):
        """处理测验页面"""
        try:
            self._stats.current_task = "处理测验页面"
            
            # 使用测验处理器处理整个测验
            if self.quiz_processor:
                success = self.quiz_processor.start_quiz_processing(self.browser.get_current_url())
                
                if success:
                    self.logger.info("测验处理完成")
                    self._stats.quizzes_completed += 1
                    # 单任务模式下，测验完成后自动停止
                    if getattr(self, '_single_task_mode', False):
                        self.logger.info("单任务模式：测验完成，停止自动化以继续下一个任务")
                        try:
                            self.stop_automation()
                        except Exception as e:
                            self.logger.warning(f"停止自动化失败: {e}")
                else:
                    self.logger.warning("测验处理失败")
                
        except Exception as e:
            self.logger.error(f"处理测验页面失败: {e}")
    
    def _check_for_popups(self):
        """检查弹窗"""
        try:
            # 优先使用超星学习通适配器检测
            if self.chaoxing_adapter:
                popup_info = self.chaoxing_adapter.detect_question_popup()
                if popup_info:
                    self.logger.info("检测到超星学习通答题弹窗")
                    self._handle_chaoxing_popup(popup_info)
                    return
            
            # 使用通用弹窗检测器
            if self.popup_detector:
                popup_info = self.popup_detector.get_last_popup_info()
                
                if popup_info and popup_info.type == PopupType.QUESTION:
                    self.logger.info("检测到问题弹窗，开始处理")
                    self._handle_question_popup(popup_info)
                
        except Exception as e:
            self.logger.error(f"检查弹窗失败: {e}")
    
    def _handle_chaoxing_popup(self, popup_info: Dict[str, Any]):
        """处理超星学习通弹窗题目"""
        try:
            question_text = popup_info["question"]["question"]
            question_type = popup_info["type"]
            options = popup_info["question"]["options"]
            
            # 使用AI生成答案
            if self.ai_model:
                answer_result = self.ai_model.generate_answer(
                    question=question_text,
                    options=[opt["text"] for opt in options],
                    question_type=question_type
                )
                
                # 执行答题
                if self.chaoxing_adapter:
                    success = self.chaoxing_adapter.answer_popup_question(
                        answer=answer_result.answer,
                        question_type=question_type
                    )
                    
                    if success:
                        self._stats.questions_answered += 1
                        self.logger.info(f"答题成功: {answer_result.answer}")
                        self._add_event("question_answered", {
                            "question": question_text,
                            "answer": answer_result.answer,
                            "confidence": answer_result.confidence
                        })
            
        except Exception as e:
            self.logger.error(f"处理超星学习通弹窗失败: {e}")
    
    def _handle_chaoxing_question(self, question_info: Dict[str, Any]):
        """处理超星学习通题目"""
        try:
            question_text = question_info["question"]["question"]
            question_type = question_info["type"]
            options = question_info["question"]["options"]
            answer_result = None
            
            # 使用AI生成答案
            if self.ai_model:
                answer_result = self.ai_model.generate_answer(
                    question=question_text,
                    options=[opt["text"] for opt in options],
                    question_type=question_type
                )
            
            if not self.answer_executor:
                self.logger.warning("答题执行器未初始化，无法处理题目")
                return

            # 构建答案信息
            answer_info = AnswerInfo(
                question_type=self._map_question_type(question_type),
                answer=(answer_result.answer if answer_result else (options[0]["text"] if options else "")),
                confidence=getattr(answer_result, "confidence", 0.0) if answer_result else 0.0
            )

            # 在页面上查找最匹配的题目元素
            questions = self.answer_executor.find_questions_on_page()
            if not questions:
                self.logger.warning("未在页面上找到题目元素，无法执行答题")
                return

            target_question = self._find_best_question_match(question_text, questions)
            if not target_question:
                self.logger.warning("未找到匹配的题目元素，跳过答题")
                return

            # 执行答题
            if self.answer_executor.execute_answer(answer_info, target_question):
                self._stats.questions_answered += 1
                self.logger.info(f"超星题目答题成功: {answer_info.answer}")
                self._add_event("question_answered", {
                    "question": question_text,
                    "answer": answer_info.answer,
                    "confidence": answer_info.confidence
                })
            
        except Exception as e:
            self.logger.error(f"处理超星学习通题目失败: {e}")
    
    def _handle_question_popup(self, popup_info: PopupInfo):
        """处理问题弹窗"""
        try:
            # 截取弹窗截图
            screenshot = self._capture_popup_screenshot(popup_info)
            
            if not screenshot:
                self.logger.warning("无法截取弹窗截图")
                return
            
            # 提取题目信息
            question_info = self.ocr_engine.extract_question_from_popup(screenshot)
            
            if not question_info.question_text:
                self.logger.warning("无法提取题目信息")
                return
            
            # 生成答案
            answer_result = self.ai_model.generate_answer(
                question=question_info.question_text,
                options=question_info.options,
                question_type=question_info.question_type
            )
            
            # 执行答题
            answer_info = AnswerInfo(
                question_type=self._map_question_type(question_info.question_type),
                answer=answer_result.answer,
                confidence=answer_result.confidence
            )
            
            # 查找问题元素并答题
            questions = self.answer_executor.find_questions_on_page()
            if questions:
                success = self.answer_executor.execute_answer(answer_info, questions[0])
                
                if success:
                    self._stats.questions_answered += 1
                    self._add_event("question_answered", {
                        "question": question_info.question_text,
                        "answer": answer_result.answer,
                        "confidence": answer_result.confidence
                    })
                
        except Exception as e:
            self.logger.error(f"处理问题弹窗失败: {e}")
    
    def _setup_video_callbacks(self):
        """设置视频回调"""
        if not self.video_monitor:
            return
        
        def on_video_start(status):
            self.logger.info("视频开始播放")
            self._add_event("video_start", status)
        
        def on_video_end(status):
            self.logger.info("视频播放结束")
            self._add_event("video_end", status)
        
        self.video_monitor.add_callback("play_start", on_video_start)
        self.video_monitor.add_callback("play_end", on_video_end)
    
    def _setup_popup_callbacks(self):
        """设置弹窗回调"""
        if not self.popup_detector:
            return
        
        def on_popup_detected(popup_info):
            self.logger.info(f"检测到弹窗: {popup_info.type}")
            self._add_event("popup_detected", popup_info)
        
        self.popup_detector.add_popup_detected_callback(on_popup_detected)
    
    def _capture_popup_screenshot(self, popup_info: PopupInfo) -> Optional[Any]:
        """截取弹窗截图"""
        try:
            if not popup_info.screenshot_path or not os.path.exists(popup_info.screenshot_path):
                self.logger.warning("弹窗截图路径不存在")
                return None
            
            # 读取截图
            image = cv2.imread(popup_info.screenshot_path)
            if image is None:
                self.logger.warning(f"无法读取弹窗截图: {popup_info.screenshot_path}")
                return None
                
            return image
        except Exception as e:
            self.logger.error(f"截取弹窗截图失败: {e}")
            return None
    
    def _map_question_type(self, question_type: str) -> QuestionType:
        """映射问题类型"""
        mapping = {
            "single_choice": QuestionType.SINGLE_CHOICE,
            "multiple_choice": QuestionType.MULTIPLE_CHOICE,
            "judgment": QuestionType.JUDGMENT,
            "fill_blank": QuestionType.FILL_BLANK
        }
        return mapping.get(question_type, QuestionType.UNKNOWN)

    def _find_best_question_match(self, target_text: str, questions: List[QuestionElement]) -> Optional[QuestionElement]:
        """
        使用简单文本相似度选择最匹配的题目元素
        """
        try:
            best_match = None
            best_score = 0.0
            for question in questions:
                score = SequenceMatcher(None, target_text, question.question_text).ratio()
                if score > best_score:
                    best_score = score
                    best_match = question
            # 设定一个较低阈值，避免误匹配完全不相关的题目
            return best_match if best_score >= 0.3 else None
        except Exception as e:
            self.logger.error(f"匹配题目元素失败: {e}")
            return None
    
    def _add_event(self, event_type: str, event_data: Any):
        """添加事件到队列"""
        try:
            self._event_queue.put((event_type, event_data))
        except Exception as e:
            self.logger.error(f"添加事件失败: {e}")
    
    def _process_event(self, event_type: str, event_data: Any):
        """处理事件"""
        try:
            callbacks = self._event_callbacks.get(event_type, [])
            for callback in callbacks:
                try:
                    callback(event_data)
                except Exception as e:
                    self.logger.error(f"事件回调执行失败: {e}")
        except Exception as e:
            self.logger.error(f"处理事件失败: {e}")
    
    def add_event_callback(self, event_type: str, callback: Callable):
        """添加事件回调"""
        if event_type in self._event_callbacks:
            self._event_callbacks[event_type].append(callback)
    
    def remove_event_callback(self, event_type: str, callback: Callable):
        """移除事件回调"""
        if event_type in self._event_callbacks and callback in self._event_callbacks[event_type]:
            self._event_callbacks[event_type].remove(callback)
    
    def get_state(self) -> WorkflowState:
        """获取当前状态"""
        return self._state
    
    def get_stats(self) -> AutomationStats:
        """获取统计信息"""
        return self._stats
    
    def get_component_stats(self) -> Dict[str, Any]:
        """获取各组件统计信息"""
        stats = {}
        
        if self.video_monitor:
            stats["video_monitor"] = {
                "is_monitoring": self.video_monitor.is_monitoring(),
                "current_status": self.video_monitor.get_current_status()
            }
        
        if self.popup_detector:
            stats["popup_detector"] = self.popup_detector.get_detection_stats()
        
        if self.answer_executor:
            stats["answer_executor"] = self.answer_executor.get_execution_stats()
        
        if self.quiz_processor:
            stats["quiz_processor"] = {
                "progress": self.quiz_processor.get_progress(),
                "stats": self.quiz_processor.get_stats()
            }
        
        if self.ai_model:
            stats["ai_model"] = {
                "is_loaded": self.ai_model.is_loaded(),
                "model_info": self.ai_model.get_model_info(),
                "stats": self.ai_model.get_stats()
            }
        
        return stats
    
    def run_demo(self):
        """运行演示模式"""
        try:
            self.logger.info("开始演示模式")
            
            # 演示各组件功能
            demo_results = {}
            
            # 演示浏览器
            demo_results["browser"] = self.browser.is_connected() if self.browser else False
            
            # 演示视频监视器
            if self.video_monitor:
                demo_results["video_monitor"] = self.video_monitor.is_monitoring()
            
            # 演示弹窗探测器
            if self.popup_detector:
                demo_results["popup_detector"] = self.popup_detector.test_detection()
            
            # 演示OCR
            if self.ocr_engine:
                demo_results["ocr_engine"] = self.ocr_engine.test_ocr()
            
            # 演示AI模型
            if self.ai_model:
                demo_results["ai_model"] = self.ai_model.test_model()
            
            self.logger.info(f"演示结果: {demo_results}")
            return demo_results
            
        except Exception as e:
            self.logger.error(f"演示模式失败: {e}")
            return {}
    
    def run_tests(self) -> Dict[str, bool]:
        """运行测试"""
        test_results = {}
        
        try:
            # 测试浏览器
            test_results["browser_connector"] = self.browser.is_connected() if self.browser else False
            
            # 测试视频监视器
            if self.video_monitor:
                test_results["video_monitor"] = True  # 基本测试
            
            # 测试弹窗探测器
            if self.popup_detector:
                test_results["popup_detector"] = self.popup_detector.test_detection()
            
            # 测试OCR
            if self.ocr_engine:
                test_results["ocr_engine"] = self.ocr_engine.test_ocr()["success"]
            
            # 测试AI模型
            if self.ai_model:
                test_results["ai_model"] = self.ai_model.test_model()["success"]
            
            # 测试答题执行器
            if self.answer_executor:
                test_results["answer_executor"] = True  # 基本测试
            
            self.logger.info(f"测试结果: {test_results}")
            return test_results
            
        except Exception as e:
            self.logger.error(f"测试失败: {e}")
            return test_results
    
    def cleanup(self):
        """清理资源"""
        try:
            self.logger.info("开始清理资源...")
            
            # 停止自动化
            if self._state == WorkflowState.RUNNING:
                self.stop_automation()
            
            # 卸载AI模型
            if self.ai_model:
                self.ai_model.unload_model()
            
            # 断开浏览器
            if self.browser:
                self.browser.disconnect()
            
            self.logger.info("资源清理完成")
            
        except Exception as e:
            self.logger.error(f"清理资源失败: {e}")
    
    def __del__(self):
        """析构函数"""
        self.cleanup()

    def run_task_and_wait(self, target_url: str, mode: AutomationMode = AutomationMode.FULL_AUTO,
                          username: Optional[str] = None, password: Optional[str] = None,
                          auto_login: bool = True, timeout: int = 3600) -> bool:
        """
        启动单个 URL 的自动化并等待其完成或超时（同步阻塞调用）。

        返回:
            bool: 如果任务完成（非超时）返回 True，超时或启动失败返回 False。
        """
        try:
            started = self.start_automation(
                target_url=target_url,
                mode=mode,
                username=username,
                password=password,
                auto_login=auto_login,
                single_task=True,
            )

            if not started:
                self.logger.error(f"无法启动自动化任务: {target_url}")
                return False

            start_time = time.time()
            while True:
                state = self.get_state()
                # 如果状态不再是运行/启动/暂停，视为该任务已结束
                if state not in [WorkflowState.RUNNING, WorkflowState.STARTING, WorkflowState.PAUSED]:
                    self.logger.info(f"任务结束: {target_url}, state={state}")
                    return True

                # 超时处理
                if time.time() - start_time > timeout:
                    self.logger.warning(f"任务超时({timeout}s)，停止: {target_url}")
                    try:
                        self.stop_automation()
                    except Exception:
                        pass
                    return False

                time.sleep(1)

        except Exception as e:
            self.logger.error(f"run_task_and_wait 出错: {e}")
            try:
                self.stop_automation()
            except Exception:
                pass
            return False