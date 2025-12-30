# -*- coding: utf-8 -*-
"""
配置管理器
负责加载、验证和管理应用程序配置
"""

import os
import json
import yaml
from pathlib import Path
from typing import Dict, Any, Optional, Union
from dataclasses import dataclass, field
import logging

from .exceptions import ConfigurationException


@dataclass
class BrowserConfig:
    """浏览器配置"""
    type: str = "chrome"
    debug_port: int = 9222
    headless: bool = False
    window_size: list = field(default_factory=lambda: [1920, 1080])
    user_data_dir: str = "~/.qizhen/chrome"
    profile_name: str = "Default"


@dataclass
class AIConfig:
    """AI模型配置"""
    # 默认使用仓库中已包含的轻量模型，避免下载失败
    model_name: str = "Qwen/Qwen2-0.5B-Instruct"
    device: str = "auto"
    use_quantization: bool = True
    quantization_bits: int = 8
    max_length: int = 2048
    temperature: float = 0.7
    top_p: float = 0.9
    cache_dir: str = "./models"


@dataclass
class MonitoringConfig:
    """监控配置"""
    check_interval: float = 2.0
    video_poll_interval: float = 1.0
    popup_check_interval: float = 0.5
    screenshot_quality: int = 80


@dataclass
class OCRConfig:
    """OCR配置"""
    language: str = "chi_sim+eng"
    psm: int = 6
    oem: int = 3
    preprocess: bool = True
    confidence_threshold: int = 30


@dataclass
class VisionConfig:
    """视觉检测配置"""
    template_match_threshold: float = 0.8
    detection_area: Optional[list] = None
    multi_monitor: bool = True
    capture_scale: float = 1.0


@dataclass
class AutomationConfig:
    """自动化配置"""
    operation_delay: list = field(default_factory=lambda: [1.0, 3.0])
    retry_attempts: int = 3
    timeout_seconds: int = 30
    random_mouse_movement: bool = True
    human_like_typing: bool = True


@dataclass
class LoggingConfig:
    """日志配置"""
    level: str = "INFO"
    file: str = "logs/qizhen.log"
    max_size: str = "10MB"
    backup_count: int = 5
    console_output: bool = True


@dataclass
class AppConfig:
    """应用程序完整配置"""
    browser: BrowserConfig = field(default_factory=BrowserConfig)
    ai: AIConfig = field(default_factory=AIConfig)
    monitoring: MonitoringConfig = field(default_factory=MonitoringConfig)
    ocr: OCRConfig = field(default_factory=OCRConfig)
    vision: VisionConfig = field(default_factory=VisionConfig)
    automation: AutomationConfig = field(default_factory=AutomationConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    
    # 其他配置
    performance: Dict[str, Any] = field(default_factory=dict)
    security: Dict[str, Any] = field(default_factory=dict)
    network: Dict[str, Any] = field(default_factory=dict)
    hotkeys: Dict[str, str] = field(default_factory=dict)
    ui: Dict[str, Any] = field(default_factory=dict)


class ConfigManager:
    """配置管理器类"""
    
    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path
        self.config: AppConfig = AppConfig()
        self.logger = logging.getLogger(__name__)
        self._load_config()
    
    def _load_config(self):
        """加载配置文件"""
        try:
            # 1. 确定配置文件路径
            if self.config_path:
                config_file = Path(self.config_path)
            else:
                # 使用默认配置文件
                config_file = Path(__file__).parent.parent.parent / "config" / "default_config.yaml"
            
            if not config_file.exists():
                self.logger.warning(f"配置文件不存在: {config_file}")
                self.logger.info("使用默认配置")
                return
            
            # 2. 加载配置文件
            with open(config_file, 'r', encoding='utf-8') as f:
                if config_file.suffix.lower() in ['.yaml', '.yml']:
                    config_data = yaml.safe_load(f)
                elif config_file.suffix.lower() == '.json':
                    config_data = json.load(f)
                else:
                    raise ConfigurationException(f"不支持的配置文件格式: {config_file.suffix}")
            
            # 3. 解析配置数据
            self._parse_config_data(config_data)
            
            self.logger.info(f"配置文件加载成功: {config_file}")
            
        except Exception as e:
            raise ConfigurationException(f"加载配置文件失败: {e}")
    
    def _parse_config_data(self, data: Dict[str, Any]):
        """解析配置数据"""
        try:
            # 浏览器配置
            if 'browser' in data:
                browser_data = data['browser']
                self.config.browser = BrowserConfig(**browser_data)
            
            # AI配置
            if 'ai' in data:
                ai_data = data['ai']
                self.config.ai = AIConfig(**ai_data)
            
            # 监控配置
            if 'monitoring' in data:
                monitoring_data = data['monitoring']
                self.config.monitoring = MonitoringConfig(**monitoring_data)
            
            # OCR配置
            if 'ocr' in data:
                ocr_data = data['ocr']
                self.config.ocr = OCRConfig(**ocr_data)
            
            # 视觉配置
            if 'vision' in data:
                vision_data = data['vision']
                self.config.vision = VisionConfig(**vision_data)
            
            # 自动化配置
            if 'automation' in data:
                automation_data = data['automation']
                self.config.automation = AutomationConfig(**automation_data)
            
            # 日志配置
            if 'logging' in data:
                logging_data = data['logging']
                self.config.logging = LoggingConfig(**logging_data)
            
            # 其他配置
            for key in ['performance', 'security', 'network', 'hotkeys', 'ui']:
                if key in data:
                    setattr(self.config, key, data[key])
            
        except Exception as e:
            raise ConfigurationException(f"解析配置数据失败: {e}")
    
    def save_config(self, config_path: Optional[str] = None) -> bool:
        """
        保存配置到文件
        
        Args:
            config_path: 保存路径，如果为None则使用原路径
            
        Returns:
            bool: 是否成功保存
        """
        try:
            save_path = config_path or self.config_path
            if not save_path:
                save_path = Path(__file__).parent.parent.parent / "config" / "user_config.yaml"
            
            save_path = Path(save_path)
            save_path.parent.mkdir(parents=True, exist_ok=True)
            
            # 转换为字典
            config_dict = self._config_to_dict()
            
            # 保存为YAML格式
            with open(save_path, 'w', encoding='utf-8') as f:
                yaml.dump(config_dict, f, default_flow_style=False, allow_unicode=True, indent=2)
            
            self.logger.info(f"配置已保存到: {save_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"保存配置失败: {e}")
            return False
    
    def _config_to_dict(self) -> Dict[str, Any]:
        """将配置对象转换为字典"""
        config_dict = {}
        
        # 处理dataclass字段
        for field_name, field_value in self.config.__dict__.items():
            if hasattr(field_value, '__dict__'):  # 是dataclass实例
                config_dict[field_name] = field_value.__dict__
            else:
                config_dict[field_name] = field_value
        
        return config_dict
    
    def get_browser_config(self) -> BrowserConfig:
        """获取浏览器配置"""
        return self.config.browser
    
    def get_ai_config(self) -> AIConfig:
        """获取AI配置"""
        return self.config.ai
    
    def get_monitoring_config(self) -> MonitoringConfig:
        """获取监控配置"""
        return self.config.monitoring
    
    def get_ocr_config(self) -> OCRConfig:
        """获取OCR配置"""
        return self.config.ocr
    
    def get_vision_config(self) -> VisionConfig:
        """获取视觉配置"""
        return self.config.vision
    
    def get_automation_config(self) -> AutomationConfig:
        """获取自动化配置"""
        return self.config.automation
    
    def get_logging_config(self) -> LoggingConfig:
        """获取日志配置"""
        return self.config.logging
    
    def get_config_value(self, key: str, default: Any = None) -> Any:
        """
        获取配置值
        
        Args:
            key: 配置键，支持点号分隔 (如 'browser.type')
            default: 默认值
            
        Returns:
            配置值
        """
        try:
            keys = key.split('.')
            value = self.config
            
            for k in keys:
                if hasattr(value, k):
                    value = getattr(value, k)
                elif isinstance(value, dict) and k in value:
                    value = value[k]
                else:
                    return default
            
            return value
            
        except Exception:
            return default
    
    def set_config_value(self, key: str, value: Any) -> bool:
        """
        设置配置值
        
        Args:
            key: 配置键，支持点号分隔
            value: 配置值
            
        Returns:
            bool: 是否成功设置
        """
        try:
            keys = key.split('.')
            config_obj = self.config
            
            # 导航到父对象
            for k in keys[:-1]:
                if hasattr(config_obj, k):
                    config_obj = getattr(config_obj, k)
                elif isinstance(config_obj, dict) and k in config_obj:
                    config_obj = config_obj[k]
                else:
                    return False
            
            # 设置值
            last_key = keys[-1]
            if hasattr(config_obj, last_key):
                setattr(config_obj, last_key, value)
            elif isinstance(config_obj, dict):
                config_obj[last_key] = value
            else:
                return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"设置配置值失败: {e}")
            return False
    
    def validate_config(self) -> bool:
        """
        验证配置有效性
        
        Returns:
            bool: 配置是否有效
        """
        try:
            # 验证浏览器类型
            if self.config.browser.type not in ['chrome', 'edge', 'firefox']:
                self.logger.error(f"无效的浏览器类型: {self.config.browser.type}")
                return False
            
            # 验证调试端口
            if not (1024 <= self.config.browser.debug_port <= 65535):
                self.logger.error(f"无效的调试端口: {self.config.browser.debug_port}")
                return False
            
            # 验证AI模型名称
            if not self.config.ai.model_name:
                self.logger.error("AI模型名称不能为空")
                return False
            
            # 验证监控间隔
            if self.config.monitoring.check_interval <= 0:
                self.logger.error("监控间隔必须大于0")
                return False
            
            # 验证OCR语言
            if not self.config.ocr.language:
                self.logger.error("OCR语言不能为空")
                return False
            
            # 验证模板匹配阈值
            if not (0.0 <= self.config.vision.template_match_threshold <= 1.0):
                self.logger.error("模板匹配阈值必须在0-1之间")
                return False
            
            self.logger.info("配置验证通过")
            return True
            
        except Exception as e:
            self.logger.error(f"配置验证失败: {e}")
            return False