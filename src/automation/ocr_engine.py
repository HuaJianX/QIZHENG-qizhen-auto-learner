# -*- coding: utf-8 -*-
"""
题目文字识别器(OCR)
从弹窗截图中提取题目文字，支持中文和英文识别
"""

import time
import logging
import re
from typing import Optional, List, Dict, Any, Tuple
from dataclasses import dataclass
from pathlib import Path
import cv2
import numpy as np
import pytesseract
from PIL import Image

from ..core.exceptions import OCRException
from ..core.config_manager import OCRConfig


@dataclass
class OCRResult:
    """OCR识别结果"""
    text: str = ""                    # 识别的文本
    confidence: float = 0.0           # 置信度
    bbox: Tuple[int, int, int, int] = (0, 0, 0, 0)  # 边界框 (x, y, w, h)
    language: str = "unknown"         # 识别语言
    processing_time: float = 0.0      # 处理时间


@dataclass
class QuestionInfo:
    """题目信息"""
    question_text: str = ""           # 问题文本
    options: List[str] = None         # 选项列表
    question_type: str = "unknown"    # 问题类型 (single_choice, multiple_choice, judgment)
    full_text: str = ""               # 完整文本
    confidence: float = 0.0           # 平均置信度


class OCREngine:
    """OCR引擎类"""
    
    def __init__(self, config: OCRConfig):
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # 初始化pytesseract
        self._setup_tesseract()
        
        # 文本清理规则
        self._cleanup_patterns = {
            "special_chars": r'[^\w\s\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]',  # 保留中英文、数字、常用标点
            "excessive_whitespace": r'\s+',
            "line_breaks": r'[\n\r]+',
            "option_prefixes": r'^[A-Z]\.|^[A-Z]、|^[0-9]\.|^[0-9]、'
        }
        
        # 题目类型识别模式
        self._question_patterns = {
            "single_choice": [
                r'[单选选择题]+.*\?',
                r'请选择.*正确的.*答案',
                r'下列.*正确的是'
            ],
            "multiple_choice": [
                r'[多选选择题]+.*\?',
                r'以下.*正确的有',
                r'.*多项选择.*'
            ],
            "judgment": [
                r'[判断题]+.*\?',
                r'.*是否正确',
                r'.*判断.*对错'
            ]
        }
        
        # 选项识别模式
        self._option_patterns = [
            r'^[A-Z]\s*[\.、]\s*',  # A. 或 A、
            r'^[0-9]\s*[\.、]\s*',  # 1. 或 1、
            r'^\([A-Z]\)\s*',      # (A)
            r'^\[[A-Z]\]\s*'       # [A]
        ]
    
    def _setup_tesseract(self):
        """设置Tesseract OCR"""
        try:
            # 检查Tesseract是否可用
            version = pytesseract.get_tesseract_version()
            self.logger.info(f"Tesseract版本: {version}")
            
            # 配置Tesseract路径（如果需要）
            # pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
            
        except Exception as e:
            self.logger.error(f"Tesseract初始化失败: {e}")
            raise OCRException(f"Tesseract初始化失败: {e}")
    
    def recognize_from_image(self, image: np.ndarray, language: Optional[str] = None) -> OCRResult:
        """
        从图像中识别文字
        
        Args:
            image: 输入图像
            language: 识别语言，如果为None则使用配置中的语言
            
        Returns:
            OCRResult对象
        """
        start_time = time.time()
        
        try:
            if language is None:
                language = self.config.language
            
            # 图像预处理
            processed_image = self._preprocess_image(image)
            
            # 执行OCR识别
            ocr_data = pytesseract.image_to_data(
                processed_image,
                lang=language,
                config=self._get_tesseract_config(),
                output_type=pytesseract.Output.DICT
            )
            
            # 提取文本和置信度
            texts = []
            confidences = []
            total_confidence = 0
            valid_words = 0
            
            for i, text in enumerate(ocr_data['text']):
                conf = int(ocr_data['conf'][i])
                if conf > self.config.confidence_threshold and text.strip():
                    texts.append(text.strip())
                    confidences.append(conf)
                    total_confidence += conf
                    valid_words += 1
            
            # 计算平均置信度
            avg_confidence = total_confidence / valid_words if valid_words > 0 else 0
            
            # 合并文本
            result_text = ' '.join(texts)
            
            # 文本后处理
            cleaned_text = self._postprocess_text(result_text)
            
            # 计算处理时间
            processing_time = time.time() - start_time
            
            # 创建结果对象
            result = OCRResult(
                text=cleaned_text,
                confidence=avg_confidence / 100.0,  # 转换为0-1范围
                bbox=(0, 0, image.shape[1], image.shape[0]),
                language=language,
                processing_time=processing_time
            )
            
            self.logger.debug(f"OCR识别完成: {len(cleaned_text)}字符, 置信度: {result.confidence:.3f}, 用时: {processing_time:.3f}秒")
            
            return result
            
        except Exception as e:
            self.logger.error(f"OCR识别失败: {e}")
            raise OCRException(f"OCR识别失败: {e}")
    
    def recognize_from_file(self, image_path: str, language: Optional[str] = None) -> OCRResult:
        """
        从图像文件中识别文字
        
        Args:
            image_path: 图像文件路径
            language: 识别语言
            
        Returns:
            OCRResult对象
        """
        try:
            # 读取图像
            image = cv2.imread(image_path)
            if image is None:
                raise OCRException(f"无法读取图像文件: {image_path}")
            
            return self.recognize_from_image(image, language)
            
        except Exception as e:
            self.logger.error(f"从文件识别失败: {e}")
            raise OCRException(f"从文件识别失败: {e}")
    
    def extract_question_from_popup(self, popup_image: np.ndarray) -> QuestionInfo:
        """
        从弹窗图像中提取题目信息
        
        Args:
            popup_image: 弹窗截图
            
        Returns:
            QuestionInfo对象
        """
        try:
            self.logger.info("开始提取题目信息...")
            
            # 1. 识别完整文本
            ocr_result = self.recognize_from_image(popup_image)
            full_text = ocr_result.text
            
            if not full_text:
                return QuestionInfo()
            
            self.logger.debug(f"识别的完整文本: {full_text[:100]}...")
            
            # 2. 分析题目结构
            question_text, options = self._parse_question_structure(full_text)
            
            # 3. 确定题目类型
            question_type = self._determine_question_type(question_text, options)
            
            # 4. 创建结果对象
            question_info = QuestionInfo(
                question_text=question_text,
                options=options,
                question_type=question_type,
                full_text=full_text,
                confidence=ocr_result.confidence
            )
            
            self.logger.info(f"题目提取完成: 类型={question_type}, 选项数={len(options)}, 置信度={ocr_result.confidence:.3f}")
            
            return question_info
            
        except Exception as e:
            self.logger.error(f"题目提取失败: {e}")
            return QuestionInfo()
    
    def _preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """预处理图像以提高OCR识别率"""
        try:
            if not self.config.preprocess:
                return image
            
            # 转换为灰度图
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image.copy()
            
            # 降噪
            denoised = cv2.fastNlMeansDenoising(gray)
            
            # 自适应直方图均衡化
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            enhanced = clahe.apply(denoised)
            
            # 二值化
            _, binary = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            # 形态学操作去噪
            kernel = np.ones((1, 1), np.uint8)
            processed = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
            
            return processed
            
        except Exception as e:
            self.logger.warning(f"图像预处理失败: {e}")
            return image
    
    def _get_tesseract_config(self) -> str:
        """获取Tesseract配置"""
        config_parts = []
        
        # 页面分割模式
        config_parts.append(f"--psm {self.config.psm}")
        
        # OCR引擎模式
        config_parts.append(f"--oem {self.config.oem}")
        
        # 其他优化选项
        config_parts.extend([
            "-c tessedit_char_whitelist=0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz.,!?;:'\"()[]{}<>/\\-+=*%$#@&^\u4e00-\u9fff\u3000-\u303f\uff00-\uffef",
            "-c preserve_interword_spaces=1",
            "-c textord_min_xheight=8"
        ])
        
        return ' '.join(config_parts)
    
    def _postprocess_text(self, text: str) -> str:
        """后处理识别的文本"""
        try:
            # 移除特殊字符（保留中英文、数字、常用标点）
            text = re.sub(self._cleanup_patterns["special_chars"], '', text)
            
            # 规范化空白字符
            text = re.sub(self._cleanup_patterns["excessive_whitespace"], ' ', text)
            
            # 处理换行
            text = re.sub(self._cleanup_patterns["line_breaks"], '\n', text)
            
            # 移除前后空白
            text = text.strip()
            
            return text
            
        except Exception as e:
            self.logger.warning(f"文本后处理失败: {e}")
            return text
    
    def _parse_question_structure(self, text: str) -> Tuple[str, List[str]]:
        """解析题目结构，分离问题和选项"""
        try:
            lines = text.split('\n')
            question_lines = []
            option_lines = []
            question_ended = False
            
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                
                # 检查是否是选项
                is_option = False
                for pattern in self._option_patterns:
                    if re.match(pattern, line):
                        option_lines.append(line)
                        question_ended = True
                        is_option = True
                        break
                
                # 如果不是选项，且问题还没结束，加入问题部分
                if not is_option and not question_ended:
                    question_lines.append(line)
                elif not is_option and question_ended:
                    # 可能是选项内容被分行
                    if option_lines:
                        option_lines[-1] += ' ' + line
            
            # 合并问题文本
            question_text = ' '.join(question_lines)
            
            # 清理选项文本
            cleaned_options = []
            for option in option_lines:
                cleaned_option = self._clean_option_text(option)
                if cleaned_option and len(cleaned_option) > 1:
                    cleaned_options.append(cleaned_option)
            
            return question_text, cleaned_options
            
        except Exception as e:
            self.logger.error(f"解析题目结构失败: {e}")
            return text, []
    
    def _clean_option_text(self, option_text: str) -> str:
        """清理选项文本"""
        try:
            # 移除选项前缀
            for pattern in self._option_patterns:
                option_text = re.sub(pattern, '', option_text)
            
            return option_text.strip()
        except Exception:
            return option_text.strip()
    
    def _determine_question_type(self, question_text: str, options: List[str]) -> str:
        """确定题目类型"""
        try:
            # 根据选项数量判断
            if len(options) == 2:
                # 检查是否是判断题
                option_texts = [opt.lower() for opt in options]
                if any(word in option_texts for word in ['正确', '错误', '对', '错', 'true', 'false', 'yes', 'no']):
                    return "judgment"
            
            # 根据问题文本判断
            question_lower = question_text.lower()
            
            for q_type, patterns in self._question_patterns.items():
                for pattern in patterns:
                    if re.search(pattern, question_lower, re.IGNORECASE):
                        return q_type
            
            # 默认根据选项数量判断
            if len(options) <= 4:
                return "single_choice"
            else:
                return "multiple_choice"
            
        except Exception as e:
            self.logger.error(f"确定题目类型失败: {e}")
            return "unknown"
    
    def batch_recognize(self, images: List[np.ndarray], language: Optional[str] = None) -> List[OCRResult]:
        """
        批量识别图像
        
        Args:
            images: 图像列表
            language: 识别语言
            
        Returns:
            OCRResult列表
        """
        results = []
        for i, image in enumerate(images):
            try:
                self.logger.debug(f"批量识别进度: {i+1}/{len(images)}")
                result = self.recognize_from_image(image, language)
                results.append(result)
            except Exception as e:
                self.logger.error(f"批量识别中第{i}张图像失败: {e}")
                results.append(OCRResult(text="", confidence=0.0))
        
        return results
    
    def extract_region_of_interest(self, image: np.ndarray, bbox: Tuple[int, int, int, int]) -> np.ndarray:
        """
        提取感兴趣区域
        
        Args:
            image: 原始图像
            bbox: 边界框 (x, y, width, height)
            
        Returns:
            ROI图像
        """
        try:
            x, y, w, h = bbox
            roi = image[y:y+h, x:x+w]
            return roi
        except Exception as e:
            self.logger.error(f"提取ROI失败: {e}")
            return image
    
    def find_text_regions(self, image: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """
        查找文本区域
        
        Args:
            image: 输入图像
            
        Returns:
            文本区域边界框列表
        """
        try:
            # 预处理图像
            processed = self._preprocess_image(image)
            
            # 使用MSER算法查找文本区域
            mser = cv2.MSER_create()
            regions, _ = mser.detectRegions(processed)
            
            # 转换为边界框
            bboxes = []
            for region in regions:
                x, y, w, h = cv2.boundingRect(region)
                # 过滤太小的区域
                if w > 20 and h > 10:
                    bboxes.append((x, y, w, h))
            
            return bboxes
            
        except Exception as e:
            self.logger.error(f"查找文本区域失败: {e}")
            return []
    
    def test_ocr(self, test_image: Optional[np.ndarray] = None) -> Dict[str, Any]:
        """
        测试OCR功能
        
        Args:
            test_image: 测试图像，如果为None则创建测试图像
            
        Returns:
            测试结果
        """
        try:
            # 创建测试图像
            if test_image is None:
                test_image = self._create_test_image()
            
            # 执行识别
            result = self.recognize_from_image(test_image)
            
            # 分析结果
            test_result = {
                "success": len(result.text) > 0,
                "recognized_text": result.text,
                "confidence": result.confidence,
                "processing_time": result.processing_time,
                "tesseract_available": True,
                "languages_available": self.get_available_languages()
            }
            
            self.logger.info(f"OCR测试完成: 成功={test_result['success']}, 置信度={result.confidence:.3f}")
            
            return test_result
            
        except Exception as e:
            self.logger.error(f"OCR测试失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "tesseract_available": False
            }
    
    def _create_test_image(self) -> np.ndarray:
        """创建测试图像"""
        # 创建一个包含测试文本的图像
        width, height = 400, 200
        image = np.ones((height, width, 3), dtype=np.uint8) * 255
        
        # 添加测试文本
        test_text = "这是一个测试题目\nA. 选项一\nB. 选项二\nC. 选项三"
        
        # 使用OpenCV添加文字
        font = cv2.FONT_HERSHEY_SIMPLEX
        y_offset = 30
        for line in test_text.split('\n'):
            cv2.putText(image, line, (20, y_offset), font, 0.6, (0, 0, 0), 2)
            y_offset += 40
        
        return image
    
    def get_available_languages(self) -> List[str]:
        """获取可用的OCR语言"""
        try:
            languages = pytesseract.get_languages()
            return languages
        except Exception as e:
            self.logger.error(f"获取可用语言失败: {e}")
            return []
    
    def update_config(self, new_config: OCRConfig):
        """更新OCR配置"""
        self.config = new_config
        self.logger.info("OCR配置已更新")
    
    def get_config(self) -> OCRConfig:
        """获取当前配置"""
        return self.config