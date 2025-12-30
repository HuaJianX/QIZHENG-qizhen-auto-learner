# -*- coding: utf-8 -*-
"""
自定义异常类
定义项目中使用的各种异常情况
"""

from typing import Optional, Dict, Any


class QizhenException(Exception):
    """基础异常类"""
    
    def __init__(self, message: str, error_code: str = "UNKNOWN", details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.details = details or {}
    
    def __str__(self) -> str:
        return f"[{self.error_code}] {self.message}"


class BrowserException(QizhenException):
    """浏览器相关异常"""
    
    def __init__(self, message: str, error_code: str = "BROWSER_ERROR", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, error_code, details)


class AIException(QizhenException):
    """AI模型相关异常"""
    
    def __init__(self, message: str, error_code: str = "AI_ERROR", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, error_code, details)


class OCRException(QizhenException):
    """OCR识别相关异常"""
    
    def __init__(self, message: str, error_code: str = "OCR_ERROR", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, error_code, details)


class VisionException(QizhenException):
    """视觉检测相关异常"""
    
    def __init__(self, message: str, error_code: str = "VISION_ERROR", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, error_code, details)


class ConfigurationException(QizhenException):
    """配置相关异常"""
    
    def __init__(self, message: str, error_code: str = "CONFIG_ERROR", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, error_code, details)


class AutomationException(QizhenException):
    """自动化流程相关异常"""
    
    def __init__(self, message: str, error_code: str = "AUTOMATION_ERROR", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, error_code, details)


class NetworkException(QizhenException):
    """网络相关异常"""
    
    def __init__(self, message: str, error_code: str = "NETWORK_ERROR", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, error_code, details)


class ResourceException(QizhenException):
    """资源相关异常（内存、显存等）"""
    
    def __init__(self, message: str, error_code: str = "RESOURCE_ERROR", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, error_code, details)


class TimeoutException(QizhenException):
    """超时异常"""
    
    def __init__(self, message: str, error_code: str = "TIMEOUT_ERROR", timeout: Optional[float] = None, details: Optional[Dict[str, Any]] = None):
        if timeout is not None:
            message = f"{message} (超时时间: {timeout}秒)"
        super().__init__(message, error_code, details)
        self.timeout = timeout


class ValidationException(QizhenException):
    """数据验证异常"""
    
    def __init__(self, message: str, error_code: str = "VALIDATION_ERROR", field: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, error_code, details)
        self.field = field