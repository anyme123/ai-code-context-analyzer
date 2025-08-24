#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
日志系统模块

提供统一的日志记录功能
支持文件日志和控制台日志
"""

import os
import logging
import logging.handlers
from pathlib import Path
from datetime import datetime


def setup_logger(
    log_level: str = "INFO",
    log_file: str = None,
    max_file_size: int = 10 * 1024 * 1024,  # 10MB
    backup_count: int = 5
):
    """
    设置应用程序日志系统
    
    Args:
        log_level: 日志级别 (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: 日志文件路径，默认为用户目录下的logs文件夹
        max_file_size: 单个日志文件最大大小（字节）
        backup_count: 保留的日志文件备份数量
    """
    
    # 确定日志级别
    level_map = {
        'DEBUG': logging.DEBUG,
        'INFO': logging.INFO,
        'WARNING': logging.WARNING,
        'ERROR': logging.ERROR,
        'CRITICAL': logging.CRITICAL
    }
    level = level_map.get(log_level.upper(), logging.INFO)
    
    # 确定日志文件路径
    if log_file is None:
        log_dir = Path.home() / ".codeanalyzer" / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = log_dir / f"codeanalyzer_{datetime.now().strftime('%Y%m%d')}.log"
    else:
        log_file = Path(log_file)
        log_file.parent.mkdir(parents=True, exist_ok=True)
    
    # 创建根日志记录器
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    
    # 清除现有的处理器
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # 创建日志格式器
    formatter = logging.Formatter(
        fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # 创建控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # 创建文件处理器（带轮转）
    try:
        file_handler = logging.handlers.RotatingFileHandler(
            filename=str(log_file),
            maxBytes=max_file_size,
            backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
        
        logging.info(f"日志系统已初始化，日志文件: {log_file}")
        
    except Exception as e:
        logging.warning(f"无法创建文件日志处理器: {e}")


def get_logger(name: str) -> logging.Logger:
    """
    获取指定名称的日志记录器
    
    Args:
        name: 日志记录器名称
        
    Returns:
        日志记录器实例
    """
    return logging.getLogger(name)


class LoggerMixin:
    """日志记录器混入类，为其他类提供日志功能"""
    
    @property
    def logger(self) -> logging.Logger:
        """获取当前类的日志记录器"""
        return logging.getLogger(self.__class__.__name__)


def log_exception(logger: logging.Logger, message: str = "发生异常"):
    """
    装饰器：自动记录函数执行中的异常
    
    Args:
        logger: 日志记录器
        message: 异常消息前缀
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                logger.error(f"{message}: {str(e)}", exc_info=True)
                raise
        return wrapper
    return decorator


def log_performance(logger: logging.Logger, message: str = "函数执行"):
    """
    装饰器：记录函数执行时间
    
    Args:
        logger: 日志记录器
        message: 性能日志消息前缀
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            import time
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                execution_time = time.time() - start_time
                logger.debug(f"{message} - {func.__name__} 执行时间: {execution_time:.3f}秒")
                return result
            except Exception as e:
                execution_time = time.time() - start_time
                logger.error(f"{message} - {func.__name__} 执行失败，耗时: {execution_time:.3f}秒")
                raise
        return wrapper
    return decorator
