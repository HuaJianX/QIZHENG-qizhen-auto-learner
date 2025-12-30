# -*- coding: utf-8 -*-
"""
日志系统设置
配置和管理应用程序的日志记录
"""

import os
import sys
import logging
import logging.handlers
from pathlib import Path
from typing import Optional
from loguru import logger as loguru_logger

from .config_manager import LoggingConfig


class InterceptHandler(logging.Handler):
    """
    拦截标准logging并将其转发到loguru
    """
    
    def emit(self, record):
        # 获取相应的Loguru级别（如果存在）
        try:
            level = loguru_logger.level(record.levelname).name
        except ValueError:
            level = record.levelno
        
        # 查找调用者的帧（来自哪个日志记录）
        frame, depth = logging.currentframe(), 2
        while frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back
            depth += 1
        
        loguru_logger.opt(depth=depth, exception=record.exc_info).log(
            level, record.getMessage()
        )


def setup_logging(config: LoggingConfig, log_dir: Optional[str] = None) -> logging.Logger:
    """
    设置日志系统
    
    Args:
        config: 日志配置
        log_dir: 日志目录，如果为None则使用配置文件中的路径
        
    Returns:
        配置好的logger实例
    """
    # 1. 确定日志目录
    if log_dir:
        log_path = Path(log_dir)
    else:
        log_path = Path(config.file).parent
    
    # 创建日志目录
    log_path.mkdir(parents=True, exist_ok=True)
    
    # 2. 配置Loguru
    loguru_logger.remove()  # 移除默认处理器
    
    # 控制台输出
    if config.console_output:
        loguru_logger.add(
            sys.stdout,
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
                   "<level>{level: <8}</level> | "
                   "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
                   "<level>{message}</level>",
            level=config.level,
            colorize=True,
            backtrace=False,
            diagnose=False
        )
    
    # 文件输出（带轮转）
    log_file = log_path / "qizhen.log"
    loguru_logger.add(
        log_file,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level=config.level,
        rotation=config.max_size,
        retention=config.backup_count,
        compression="zip",
        encoding="utf-8",
        backtrace=True,
        diagnose=True
    )
    
    # 错误日志单独文件
    error_log_file = log_path / "qizhen_errors.log"
    loguru_logger.add(
        error_log_file,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}\n{exception}",
        level="ERROR",
        rotation="10 MB",
        retention=10,
        compression="zip",
        encoding="utf-8",
        backtrace=True,
        diagnose=True
    
    )
    
    # 3. 配置标准logging拦截
    logging.basicConfig(handlers=[InterceptHandler()], level=0, force=True)
    
    # 4. 设置特定库的日志级别
    # 减少Selenium的日志输出
    logging.getLogger("selenium").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)
    
    # 减少Transformers的日志输出
    logging.getLogger("transformers").setLevel(logging.WARNING)
    logging.getLogger("torch").setLevel(logging.WARNING)
    
    # 减少OpenCV的日志输出
    logging.getLogger("cv2").setLevel(logging.WARNING)
    
    # 5. 创建并返回标准logger
    logger = logging.getLogger("qizhen")
    logger.setLevel(getattr(logging, config.level.upper()))
    
    logger.info("日志系统初始化完成")
    logger.info(f"日志级别: {config.level}")
    logger.info(f"日志文件: {log_file}")
    logger.info(f"错误日志: {error_log_file}")
    
    return logger


def get_logger(name: str = "qizhen") -> logging.Logger:
    """
    获取指定名称的logger
    
    Args:
        name: logger名称
        
    Returns:
        logger实例
    """
    return logging.getLogger(name)


def set_log_level(level: str, module: Optional[str] = None):
    """
    设置日志级别
    
    Args:
        level: 日志级别 (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        module: 模块名称，如果为None则设置根logger
    """
    log_level = getattr(logging, level.upper(), logging.INFO)
    
    if module:
        logging.getLogger(module).setLevel(log_level)
    else:
        logging.getLogger().setLevel(log_level)
        loguru_logger.level(level.upper())


def add_log_file(filepath: str, level: str = "INFO", format: Optional[str] = None):
    """
    添加额外的日志文件
    
    Args:
        filepath: 日志文件路径
        level: 日志级别
        format: 日志格式
    """
    if format is None:
        format = "{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}"
    
    loguru_logger.add(
        filepath,
        format=format,
        level=level,
        rotation="10 MB",
        retention=5,
        compression="zip",
        encoding="utf-8"
    )


def remove_log_file(filepath: str):
    """
    移除日志文件
    
    Args:
        filepath: 日志文件路径
    """
    for handler in loguru_logger._core.handlers.values():
        if hasattr(handler, '_file') and str(handler._file.path) == filepath:
            loguru_logger.remove(handler._id)
            break


# 创建日志装饰器
def log_function_call(level: str = "DEBUG"):
    """
    函数调用日志装饰器
    
    Args:
        level: 日志级别
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            logger = get_logger(func.__module__)
            logger.log(getattr(logging, level.upper()), f"调用函数: {func.__name__}")
            try:
                result = func(*args, **kwargs)
                logger.log(getattr(logging, level.upper()), f"函数 {func.__name__} 执行成功")
                return result
            except Exception as e:
                logger.error(f"函数 {func.__name__} 执行失败: {e}")
                raise
        return wrapper
    return decorator


# 性能监控装饰器
def log_performance(level: str = "DEBUG"):
    """
    性能监控日志装饰器
    
    Args:
        level: 日志级别
    """
    import time
    import functools
    
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            logger = get_logger(func.__module__)
            start_time = time.time()
            
            try:
                result = func(*args, **kwargs)
                execution_time = time.time() - start_time
                logger.log(getattr(logging, level.upper()), 
                          f"函数 {func.__name__} 执行时间: {execution_time:.3f}秒")
                return result
            except Exception as e:
                execution_time = time.time() - start_time
                logger.error(f"函数 {func.__name__} 执行失败，用时: {execution_time:.3f}秒，错误: {e}")
                raise
        return wrapper
    return decorator