# -*- coding: utf-8 -*-
"""
视觉弹窗探测器
使用计算机视觉技术检测答题弹窗的出现
"""

import time
import threading
import logging
import platform
from pathlib import Path
from typing import Optional, List, Tuple, Callable, Dict, Any
from dataclasses import dataclass
from enum import Enum
import cv2
import numpy as np
from PIL import ImageGrab

# Windows特定导入
if platform.system() == "Windows":
    try:
        import win32con
        import win32gui
        import win32api
        _WINDOWS_AVAILABLE = True
    except ImportError:
        _WINDOWS_AVAILABLE = False
        logging.warning("Windows API不可用，部分功能将受限")
else:
    _WINDOWS_AVAILABLE = False

from ..core.exceptions import VisionException
from ..core.config_manager import VisionConfig


class PopupType(Enum):
    """弹窗类型枚举"""
    QUESTION = "question"        # 问题弹窗
    ALERT = "alert"              # 警告弹窗
    CONFIRM = "confirm"          # 确认弹窗
    UNKNOWN = "unknown"          # 未知类型


@dataclass
class PopupInfo:
    """弹窗信息"""
    type: PopupType = PopupType.UNKNOWN
    position: Tuple[int, int, int, int] = (0, 0, 0, 0)  # x, y, width, height
    confidence: float = 0.0
    timestamp: float = 0.0
    screenshot_path: Optional[str] = None


class PopupDetector:
    """弹窗探测器类"""
    
    def __init__(self, config: VisionConfig):
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # 检测状态
        self._detecting = False
        self._detect_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        
        # 检测区域
        self._detection_area = config.detection_area  # [x, y, width, height]
        self._last_popup_info: Optional[PopupInfo] = None
        
        # 回调函数
        self._popup_detected_callbacks: List[Callable[[PopupInfo], None]] = []
        self._popup_disappeared_callbacks: List[Callable[[], None]] = []
        
        # 模板图像（用于匹配）
        self._templates: Dict[str, np.ndarray] = {}
        self._load_templates()
        
        # 检测结果缓存
        self._detection_cache: Dict[str, Any] = {
            "last_detected_time": 0,
            "detection_count": 0,
            "false_positive_count": 0
        }
    
    def _load_templates(self):
        """加载弹窗模板图像"""
        try:
            # 这里可以加载预定义的弹窗模板
            # 例如：问题弹窗的标题栏、按钮等特征
            
            template_dir = Path(__file__).parent.parent / "resources" / "templates"
            if template_dir.exists():
                template_files = [
                    "question_popup.png",
                    "alert_popup.png", 
                    "confirm_button.png",
                    "close_button.png"
                ]
                
                for template_file in template_files:
                    file_path = template_dir / template_file
                    if file_path.exists():
                        template = cv2.imread(str(file_path), cv2.IMREAD_COLOR)
                        if template is not None:
                            self._templates[template_file] = template
                            self.logger.debug(f"加载模板: {template_file}")
            
            # 如果没有预定义模板，创建一些基本的模板
            if not self._templates:
                self._create_basic_templates()
                
        except Exception as e:
            self.logger.warning(f"加载模板失败: {e}")
            self._create_basic_templates()
    
    def _create_basic_templates(self):
        """创建基本的弹窗模板"""
        try:
            # 创建问题弹窗标题栏模板 (400x30)
            question_template = np.zeros((30, 400, 3), dtype=np.uint8)
            question_template[:] = (240, 240, 240)  # 浅灰色背景
            
            # 添加边框
            cv2.rectangle(question_template, (0, 0), (399, 29), (200, 200, 200), 1)
            
            # 添加文字区域特征
            cv2.rectangle(question_template, (10, 5), (390, 25), (255, 255, 255), -1)
            
            self._templates["question_title"] = question_template
            
            # 创建确认按钮模板 (80x30)
            button_template = np.zeros((30, 80, 3), dtype=np.uint8)
            button_template[:] = (74, 144, 226)  # 蓝色按钮
            cv2.rectangle(button_template, (0, 0), (79, 29), (50, 100, 180), 2)
            
            self._templates["confirm_button"] = button_template
            
            self.logger.debug("已创建基本模板")
            
        except Exception as e:
            self.logger.error(f"创建基本模板失败: {e}")
    
    def start_detection(self) -> bool:
        """
        开始弹窗检测
        
        Returns:
            bool: 是否成功启动
        """
        try:
            if self._detecting:
                self.logger.warning("检测已在运行中")
                return True
            
            self.logger.info("开始弹窗检测...")
            self._detecting = True
            self._stop_event.clear()
            
            # 启动检测线程
            self._detect_thread = threading.Thread(
                target=self._detection_loop,
                name="PopupDetector",
                daemon=True
            )
            self._detect_thread.start()
            
            return True
            
        except Exception as e:
            self.logger.error(f"启动检测失败: {e}")
            self._detecting = False
            return False
    
    def stop_detection(self) -> bool:
        """
        停止弹窗检测
        
        Returns:
            bool: 是否成功停止
        """
        try:
            if not self._detecting:
                return True
            
            self.logger.info("停止弹窗检测...")
            self._detecting = False
            self._stop_event.set()
            
            # 等待检测线程结束
            if self._detect_thread and self._detect_thread.is_alive():
                self._detect_thread.join(timeout=5.0)
            
            self._detect_thread = None
            return True
            
        except Exception as e:
            self.logger.error(f"停止检测失败: {e}")
            return False
    
    def _detection_loop(self):
        """检测循环"""
        self.logger.debug("弹窗检测循环已启动")
        
        while self._detecting and not self._stop_event.is_set():
            try:
                # 执行检测
                popup_info = self._detect_popup()
                
                if popup_info:
                    # 弹窗检测到
                    if (self._last_popup_info is None or 
                        self._is_new_popup(popup_info, self._last_popup_info)):
                        
                        self._last_popup_info = popup_info
                        # 保存截图
                        self._save_popup_screenshot(popup_info)
                        
                        self._trigger_popup_detected(popup_info)
                        
                        self._detection_cache["last_detected_time"] = time.time()
                        self._detection_cache["detection_count"] += 1
                else:
                    # 没有检测到弹窗
                    if self._last_popup_info is not None:
                        # 之前检测到的弹窗消失了
                        self._last_popup_info = None
                        self._trigger_popup_disappeared()
                
                # 等待下一次检测
                self._stop_event.wait(0.5)  # 500ms检测间隔
                
            except Exception as e:
                self.logger.error(f"检测循环错误: {e}")
                self._stop_event.wait(1.0)  # 出错时延长等待时间
        
        self.logger.debug("弹窗检测循环已结束")
    
    def _detect_popup(self) -> Optional[PopupInfo]:
        """
        执行弹窗检测
        
        Returns:
            检测到的弹窗信息或None
        """
        try:
            # 1. 截取屏幕
            screenshot = self._capture_screen()
            if screenshot is None:
                return None
            
            # 2. 预处理图像
            processed_image = self._preprocess_image(screenshot)
            
            # 3. 模板匹配检测
            popup_info = self._template_matching_detection(processed_image)
            
            if popup_info:
                return popup_info
            
            # 4. 特征检测（如果没有模板匹配成功）
            popup_info = self._feature_based_detection(processed_image)
            
            return popup_info
            
        except Exception as e:
            self.logger.error(f"弹窗检测失败: {e}")
            return None
    
    def _capture_screen(self) -> Optional[np.ndarray]:
        """截取屏幕图像"""
        try:
            # 获取屏幕尺寸
            if self._detection_area:
                x, y, width, height = self._detection_area
                bbox = (x, y, x + width, y + height)
            else:
                # 使用多显示器支持
                if self.config.multi_monitor and _WINDOWS_AVAILABLE:
                    # 获取虚拟屏幕范围
                    left = win32api.GetSystemMetrics(win32con.SM_XVIRTUALSCREEN)
                    top = win32api.GetSystemMetrics(win32con.SM_YVIRTUALSCREEN)
                    width = win32api.GetSystemMetrics(win32con.SM_CXVIRTUALSCREEN)
                    height = win32api.GetSystemMetrics(win32con.SM_CYVIRTUALSCREEN)
                    bbox = (left, top, left + width, top + height)
                else:
                    # 只捕获主屏幕或使用默认尺寸
                    if _WINDOWS_AVAILABLE:
                        width = win32api.GetSystemMetrics(win32con.SM_CXSCREEN)
                        height = win32api.GetSystemMetrics(win32con.SM_CYSCREEN)
                    else:
                        # 默认屏幕尺寸
                        width, height = 1920, 1080
                    bbox = (0, 0, width, height)
            
            # 截取屏幕
            screenshot = ImageGrab.grab(bbox=bbox)
            
            # 转换为OpenCV格式
            screenshot_array = np.array(screenshot)
            screenshot_array = cv2.cvtColor(screenshot_array, cv2.COLOR_RGB2BGR)
            
            return screenshot_array
            
        except Exception as e:
            self.logger.error(f"屏幕截图失败: {e}")
            return None
    
    def _preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """预处理图像"""
        try:
            # 调整大小（如果配置了缩放）
            if self.config.capture_scale != 1.0:
                new_width = int(image.shape[1] * self.config.capture_scale)
                new_height = int(image.shape[0] * self.config.capture_scale)
                image = cv2.resize(image, (new_width, new_height))
            
            # 转换为灰度图
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # 高斯模糊降噪
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            
            # 自适应阈值二值化
            binary = cv2.adaptiveThreshold(
                blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                cv2.THRESH_BINARY_INV, 11, 2
            )
            
            return binary
            
        except Exception as e:
            self.logger.error(f"图像预处理失败: {e}")
            return image
    
    def _template_matching_detection(self, image: np.ndarray) -> Optional[PopupInfo]:
        """模板匹配检测"""
        try:
            best_match = None
            best_confidence = 0.0
            best_position = (0, 0, 0, 0)
            best_type = PopupType.UNKNOWN
            
            for template_name, template in self._templates.items():
                # 确保模板和图像都是单通道
                if len(template.shape) == 3:
                    template_gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)
                else:
                    template_gray = template
                
                if len(image.shape) == 3:
                    image_gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
                else:
                    image_gray = image
                
                # 执行模板匹配
                result = cv2.matchTemplate(image_gray, template_gray, cv2.TM_CCOEFF_NORMED)
                
                # 找到最佳匹配位置
                min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
                
                if max_val > best_confidence and max_val > self.config.template_match_threshold:
                    best_confidence = max_val
                    best_position = (
                        max_loc[0], max_loc[1], 
                        template.shape[1], template.shape[0]
                    )
                    
                    # 根据模板类型确定弹窗类型
                    if "question" in template_name.lower():
                        best_type = PopupType.QUESTION
                    elif "alert" in template_name.lower():
                        best_type = PopupType.ALERT
                    else:
                        best_type = PopupType.UNKNOWN
            
            if best_confidence > self.config.template_match_threshold:
                return PopupInfo(
                    type=best_type,
                    position=best_position,
                    confidence=best_confidence,
                    timestamp=time.time()
                )
            
            return None
            
        except Exception as e:
            self.logger.error(f"模板匹配检测失败: {e}")
            return None
    
    def _feature_based_detection(self, image: np.ndarray) -> Optional[PopupInfo]:
        """基于特征的检测方法"""
        try:
            # 1. 边缘检测
            edges = cv2.Canny(image, 50, 150)
            
            # 2. 查找轮廓
            contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # 3. 分析轮廓特征
            for contour in contours:
                area = cv2.contourArea(contour)
                
                # 过滤太小的轮廓
                if area < 1000:  # 最小面积阈值
                    continue
                
                # 获取轮廓的边界矩形
                x, y, w, h = cv2.boundingRect(contour)
                
                # 分析矩形特征
                aspect_ratio = w / float(h)
                
                # 弹窗通常有较规则的矩形形状
                if 0.5 <= aspect_ratio <= 3.0 and w > 200 and h > 100:
                    # 检查内部是否有按钮特征
                    roi = image[y:y+h, x:x+w]
                    if self._has_button_features(roi):
                        return PopupInfo(
                            type=PopupType.QUESTION,  # 假设是问题弹窗
                            position=(x, y, w, h),
                            confidence=0.7,  # 特征检测的置信度较低
                            timestamp=time.time()
                        )
            
            return None
            
        except Exception as e:
            self.logger.error(f"特征检测失败: {e}")
            return None
    
    def _has_button_features(self, image: np.ndarray) -> bool:
        """检查图像中是否有按钮特征"""
        try:
            # 查找矩形区域
            contours, _ = cv2.findContours(image, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            button_count = 0
            for contour in contours:
                # 近似多边形
                epsilon = 0.02 * cv2.arcLength(contour, True)
                approx = cv2.approxPolyDP(contour, epsilon, True)
                
                # 如果是矩形（4个顶点）
                if len(approx) == 4:
                    x, y, w, h = cv2.boundingRect(approx)
                    
                    # 按钮通常有特定的宽高比
                    aspect_ratio = w / float(h)
                    if 2.0 <= aspect_ratio <= 5.0 and w > 50 and h > 20:
                        button_count += 1
            
            # 如果有多个按钮特征，可能是弹窗
            return button_count >= 2
            
        except Exception:
            return False
    
    def _is_new_popup(self, new_popup: PopupInfo, old_popup: PopupInfo) -> bool:
        """判断是否是新的弹窗"""
        try:
            # 检查位置变化
            x1, y1, w1, h1 = new_popup.position
            x2, y2, w2, h2 = old_popup.position
            
            # 计算位置差异
            position_diff = abs(x1 - x2) + abs(y1 - y2)
            size_diff = abs(w1 - w2) + abs(h1 - h2)
            
            # 如果位置和大小都相似，认为是同一个弹窗
            return position_diff > 50 or size_diff > 50
            
        except Exception:
            return True
    
    def _trigger_popup_detected(self, popup_info: PopupInfo):
        """触发弹窗检测回调"""
        for callback in self._popup_detected_callbacks:
            try:
                callback(popup_info)
            except Exception as e:
                self.logger.error(f"弹窗检测回调执行失败: {e}")
    
    def _trigger_popup_disappeared(self):
        """触发弹窗消失回调"""
        for callback in self._popup_disappeared_callbacks:
            try:
                callback()
            except Exception as e:
                self.logger.error(f"弹窗消失回调执行失败: {e}")
    
    def _save_popup_screenshot(self, popup_info: PopupInfo):
        """保存弹窗截图"""
        try:
            # 截取屏幕
            screenshot = self._capture_screen()
            if screenshot is None:
                return
            
            # 提取弹窗区域
            x, y, w, h = popup_info.position
            
            # 考虑检测区域偏移
            if self._detection_area:
                offset_x, offset_y = self._detection_area[:2]
                x += offset_x
                y += offset_y
            
            # 添加一些边距
            margin = 20
            x1 = max(0, x - margin)
            y1 = max(0, y - margin)
            x2 = min(screenshot.shape[1], x + w + margin)
            y2 = min(screenshot.shape[0], y + h + margin)
            
            popup_image = screenshot[y1:y2, x1:x2]
            
            # 保存截图
            screenshot_dir = Path("screenshots") / "popups"
            screenshot_dir.mkdir(parents=True, exist_ok=True)
            
            timestamp = int(time.time())
            filename = f"popup_{timestamp}.png"
            filepath = screenshot_dir / filename
            
            cv2.imwrite(str(filepath), popup_image)
            
            popup_info.screenshot_path = str(filepath)
            self.logger.debug(f"弹窗截图已保存: {filepath}")
            
        except Exception as e:
            self.logger.error(f"保存弹窗截图失败: {e}")
    
    def add_popup_detected_callback(self, callback: Callable[[PopupInfo], None]):
        """添加弹窗检测回调"""
        self._popup_detected_callbacks.append(callback)
    
    def add_popup_disappeared_callback(self, callback: Callable[[], None]):
        """添加弹窗消失回调"""
        self._popup_disappeared_callbacks.append(callback)
    
    def remove_popup_detected_callback(self, callback: Callable[[PopupInfo], None]):
        """移除弹窗检测回调"""
        if callback in self._popup_detected_callbacks:
            self._popup_detected_callbacks.remove(callback)
    
    def remove_popup_disappeared_callback(self, callback: Callable[[], None]):
        """移除弹窗消失回调"""
        if callback in self._popup_disappeared_callbacks:
            self._popup_disappeared_callbacks.remove(callback)
    
    def set_detection_area(self, x: int, y: int, width: int, height: int):
        """
        设置检测区域
        
        Args:
            x: 左上角X坐标
            y: 左上角Y坐标
            width: 区域宽度
            height: 区域高度
        """
        self._detection_area = [x, y, width, height]
        self.logger.info(f"检测区域已设置: x={x}, y={y}, w={width}, h={height}")
    
    def get_detection_stats(self) -> Dict[str, Any]:
        """获取检测统计信息"""
        return {
            "is_detecting": self._detecting,
            "detection_count": self._detection_cache["detection_count"],
            "false_positive_count": self._detection_cache["false_positive_count"],
            "last_detected_time": self._detection_cache["last_detected_time"],
            "templates_loaded": len(self._templates),
            "detection_area": self._detection_area,
            "current_popup": self._last_popup_info
        }
    
    def is_detecting(self) -> bool:
        """检查是否正在检测"""
        return self._detecting
    
    def get_last_popup_info(self) -> Optional[PopupInfo]:
        """获取最后检测到的弹窗信息"""
        return self._last_popup_info
    
    def update_templates(self, templates: Dict[str, np.ndarray]):
        """更新检测模板"""
        self._templates.update(templates)
        self.logger.info(f"已更新 {len(templates)} 个检测模板")
    
    def calibrate_for_screen(self):
        """针对当前屏幕进行校准"""
        try:
            if not _WINDOWS_AVAILABLE:
                self.logger.info("非Windows系统，跳过屏幕校准")
                return
            
            # 获取屏幕信息
            if self.config.multi_monitor:
                width = win32api.GetSystemMetrics(win32con.SM_CXVIRTUALSCREEN)
                height = win32api.GetSystemMetrics(win32con.SM_CYVIRTUALSCREEN)
            else:
                width = win32api.GetSystemMetrics(win32con.SM_CXSCREEN)
                height = win32api.GetSystemMetrics(win32con.SM_CYSCREEN)
            
            self.logger.info(f"屏幕校准完成: {width}x{height}")
            
            # 可以根据屏幕尺寸调整检测参数
            if width < 1920:  # 小屏幕
                self.config.template_match_threshold = min(0.9, self.config.template_match_threshold)
            
        except Exception as e:
            self.logger.error(f"屏幕校准失败: {e}")
    
    def test_detection(self) -> bool:
        """测试检测功能"""
        try:
            self.logger.info("开始检测功能测试...")
            
            # 执行一次检测
            popup_info = self._detect_popup()
            
            if popup_info:
                self.logger.info(f"测试检测成功: {popup_info}")
                return True
            else:
                self.logger.info("测试检测未找到弹窗")
                return False
                
        except Exception as e:
            self.logger.error(f"检测功能测试失败: {e}")
            return False