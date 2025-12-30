# 自动化模块初始化
"""
自动化模块
包含浏览器连接器、视频监控、自动化执行等功能
"""

from .browser_connector import BrowserConnector
from .video_monitor import VideoMonitor
from .popup_detector import PopupDetector
from .ocr_engine import OCREngine
from .answer_executor import AnswerExecutor
from .quiz_processor import QuizProcessor
from .workflow_controller import WorkflowController

__all__ = [
    'BrowserConnector',
    'VideoMonitor',
    'PopupDetector', 
    'OCREngine',
    'AnswerExecutor',
    'QuizProcessor',
    'WorkflowController'
]