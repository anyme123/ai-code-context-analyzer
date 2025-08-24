#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文件管理模块

负责文件系统操作、项目管理和文件过滤
支持智能文件筛选、搜索和监控
"""

import os
import re
import fnmatch
from pathlib import Path
from typing import List, Dict, Set, Optional, Callable, Iterator
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor
import threading

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    WATCHDOG_AVAILABLE = True
except ImportError:
    WATCHDOG_AVAILABLE = False

from app.utils.logger import LoggerMixin, log_exception


@dataclass
class FileInfo:
    """文件信息类"""
    path: str
    name: str
    size: int
    modified_time: float
    is_directory: bool
    extension: str = ""
    relative_path: str = ""


@dataclass
class ProjectInfo:
    """项目信息类"""
    name: str
    path: str
    total_files: int = 0
    total_size: int = 0
    languages: Dict[str, int] = None
    last_analyzed: Optional[str] = None
    
    def __post_init__(self):
        if self.languages is None:
            self.languages = {}


class FileChangeHandler(FileSystemEventHandler):
    """文件变化监控处理器"""
    
    def __init__(self, callback: Callable[[str, str], None]):
        """
        初始化文件变化处理器
        
        Args:
            callback: 文件变化回调函数，参数为(event_type, file_path)
        """
        self.callback = callback
        self.logger = LoggerMixin().logger
    
    def on_modified(self, event):
        if not event.is_directory:
            self.callback('modified', event.src_path)
    
    def on_created(self, event):
        if not event.is_directory:
            self.callback('created', event.src_path)
    
    def on_deleted(self, event):
        if not event.is_directory:
            self.callback('deleted', event.src_path)
    
    def on_moved(self, event):
        if not event.is_directory:
            self.callback('moved', f"{event.src_path} -> {event.dest_path}")


class FileManager(LoggerMixin):
    """文件管理器主类"""
    
    def __init__(self, config_manager=None):
        """
        初始化文件管理器
        
        Args:
            config_manager: 配置管理器实例
        """
        self.config_manager = config_manager
        self.current_project = None
        self.file_cache = {}  # 文件信息缓存
        self.observer = None  # 文件监控器
        self.change_callbacks = []  # 文件变化回调列表
        self._lock = threading.Lock()
    
    def set_project(self, project_path: str) -> ProjectInfo:
        """
        设置当前项目
        
        Args:
            project_path: 项目路径
            
        Returns:
            项目信息
        """
        project_path = Path(project_path).resolve()
        
        if not project_path.exists():
            raise FileNotFoundError(f"项目路径不存在: {project_path}")
        
        if not project_path.is_dir():
            raise ValueError(f"项目路径必须是目录: {project_path}")
        
        # 停止之前的文件监控
        self.stop_file_watching()
        
        # 创建项目信息
        self.current_project = ProjectInfo(
            name=project_path.name,
            path=str(project_path)
        )
        
        # 扫描项目文件
        self._scan_project()
        
        # 启动文件监控
        if self.config_manager and self.config_manager.get('performance.enable_file_watching', True):
            self.start_file_watching()
        
        self.logger.info(f"已设置项目: {self.current_project.name} ({self.current_project.total_files} 个文件)")
        return self.current_project
    
    def _scan_project(self):
        """扫描项目文件"""
        if not self.current_project:
            return
        
        project_path = Path(self.current_project.path)
        total_files = 0
        total_size = 0
        languages = {}
        
        # 获取忽略模式
        ignore_patterns = self._get_ignore_patterns()
        include_extensions = self._get_include_extensions()
        
        for file_info in self.scan_directory(project_path, ignore_patterns, include_extensions):
            if not file_info.is_directory:
                total_files += 1
                total_size += file_info.size
                
                # 统计语言
                if file_info.extension:
                    ext = file_info.extension.lower()
                    languages[ext] = languages.get(ext, 0) + 1
        
        # 更新项目信息
        self.current_project.total_files = total_files
        self.current_project.total_size = total_size
        self.current_project.languages = languages
    
    def scan_directory(self, directory: Path, ignore_patterns: List[str] = None, 
                      include_extensions: List[str] = None) -> Iterator[FileInfo]:
        """
        扫描目录并返回文件信息
        
        Args:
            directory: 目录路径
            ignore_patterns: 忽略模式列表
            include_extensions: 包含的文件扩展名列表
            
        Yields:
            FileInfo: 文件信息对象
        """
        if ignore_patterns is None:
            ignore_patterns = self._get_ignore_patterns()
        
        if include_extensions is None:
            include_extensions = self._get_include_extensions()
        
        try:
            for root, dirs, files in os.walk(directory):
                root_path = Path(root)
                
                # 过滤忽略的目录
                dirs[:] = [d for d in dirs if not self._should_ignore(root_path / d, ignore_patterns)]
                
                # 处理目录
                for dir_name in dirs:
                    dir_path = root_path / dir_name
                    relative_path = str(dir_path.relative_to(directory))
                    
                    yield FileInfo(
                        path=str(dir_path),
                        name=dir_name,
                        size=0,
                        modified_time=dir_path.stat().st_mtime,
                        is_directory=True,
                        relative_path=relative_path
                    )
                
                # 处理文件
                for file_name in files:
                    file_path = root_path / file_name
                    
                    # 检查是否应该忽略
                    if self._should_ignore(file_path, ignore_patterns):
                        continue
                    
                    # 检查文件扩展名
                    extension = file_path.suffix[1:].lower()
                    if include_extensions and extension not in include_extensions:
                        continue
                    
                    try:
                        stat_info = file_path.stat()
                        relative_path = str(file_path.relative_to(directory))
                        
                        yield FileInfo(
                            path=str(file_path),
                            name=file_name,
                            size=stat_info.st_size,
                            modified_time=stat_info.st_mtime,
                            is_directory=False,
                            extension=extension,
                            relative_path=relative_path
                        )
                    except (OSError, PermissionError) as e:
                        self.logger.warning(f"无法访问文件 {file_path}: {e}")
                        continue
                        
        except (OSError, PermissionError) as e:
            self.logger.error(f"扫描目录失败 {directory}: {e}")
    
    def _should_ignore(self, path: Path, ignore_patterns: List[str]) -> bool:
        """检查路径是否应该被忽略"""
        path_str = str(path)
        path_name = path.name
        
        # 检查隐藏文件/目录
        if path_name.startswith('.') and path_name not in ['.', '..']:
            return True
        
        # 检查忽略模式
        for pattern in ignore_patterns:
            if fnmatch.fnmatch(path_name, pattern) or fnmatch.fnmatch(path_str, pattern):
                return True
            
            # 检查路径中是否包含忽略的目录
            if pattern in path.parts:
                return True
        
        return False
    
    def _get_ignore_patterns(self) -> List[str]:
        """获取忽略模式列表"""
        if self.config_manager:
            patterns = []
            patterns.extend(self.config_manager.get('parsing.ignore_patterns.directories', []))
            patterns.extend(self.config_manager.get('parsing.ignore_patterns.files', []))
            return patterns
        
        # 默认忽略模式
        return [
            '__pycache__', '.git', 'node_modules', 'build', 'dist',
            '.vscode', '.idea', 'target', 'bin', 'obj', '.next', '.nuxt',
            '*.log', '*.tmp', '*.cache', '*.pyc', '*.pyo'
        ]
    
    def _get_include_extensions(self) -> List[str]:
        """获取包含的文件扩展名列表"""
        if self.config_manager:
            return self.config_manager.get('parsing.include_extensions', [])
        
        # 默认支持的扩展名
        return [
            'py', 'js', 'ts', 'tsx', 'jsx', 'java', 'cpp', 'c', 'h',
            'hpp', 'cs', 'go', 'rs', 'rb', 'php', 'swift', 'kt',
            'dart', 'html', 'css', 'scss', 'sass', 'vue', 'svelte',
            'yml', 'yaml', 'json', 'xml', 'sql', 'sh', 'bash', 'lua', 'r'
        ]

    def search_files(self, query: str, search_content: bool = False,
                    case_sensitive: bool = False, use_regex: bool = False) -> List[FileInfo]:
        """
        搜索文件

        Args:
            query: 搜索查询
            search_content: 是否搜索文件内容
            case_sensitive: 是否区分大小写
            use_regex: 是否使用正则表达式

        Returns:
            匹配的文件信息列表
        """
        if not self.current_project:
            return []

        results = []
        project_path = Path(self.current_project.path)

        # 编译搜索模式
        if use_regex:
            try:
                flags = 0 if case_sensitive else re.IGNORECASE
                pattern = re.compile(query, flags)
            except re.error as e:
                self.logger.error(f"正则表达式错误: {e}")
                return []
        else:
            if not case_sensitive:
                query = query.lower()

        # 搜索文件名
        for file_info in self.scan_directory(project_path):
            if file_info.is_directory:
                continue

            # 搜索文件名
            filename = file_info.name if case_sensitive else file_info.name.lower()

            if use_regex:
                if pattern.search(filename):
                    results.append(file_info)
                    continue
            else:
                if query in filename:
                    results.append(file_info)
                    continue

            # 搜索文件内容
            if search_content:
                try:
                    with open(file_info.path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()

                    if not case_sensitive:
                        content = content.lower()

                    if use_regex:
                        if pattern.search(content):
                            results.append(file_info)
                    else:
                        if query in content:
                            results.append(file_info)

                except Exception as e:
                    self.logger.debug(f"搜索文件内容失败 {file_info.path}: {e}")

        return results

    def get_file_info(self, filepath: str) -> Optional[FileInfo]:
        """
        获取文件信息

        Args:
            filepath: 文件路径

        Returns:
            文件信息，如果文件不存在则返回None
        """
        filepath = str(Path(filepath).resolve())

        # 检查缓存
        with self._lock:
            if filepath in self.file_cache:
                cached_info = self.file_cache[filepath]
                # 检查文件是否被修改
                try:
                    current_mtime = os.path.getmtime(filepath)
                    if current_mtime == cached_info.modified_time:
                        return cached_info
                except OSError:
                    # 文件不存在，从缓存中删除
                    del self.file_cache[filepath]
                    return None

        # 获取文件信息
        try:
            path = Path(filepath)
            if not path.exists():
                return None

            stat_info = path.stat()

            file_info = FileInfo(
                path=filepath,
                name=path.name,
                size=stat_info.st_size,
                modified_time=stat_info.st_mtime,
                is_directory=path.is_dir(),
                extension=path.suffix[1:].lower() if path.suffix else ""
            )

            # 计算相对路径
            if self.current_project:
                try:
                    project_path = Path(self.current_project.path)
                    file_info.relative_path = str(path.relative_to(project_path))
                except ValueError:
                    # 文件不在项目目录中
                    file_info.relative_path = filepath

            # 更新缓存
            with self._lock:
                self.file_cache[filepath] = file_info

            return file_info

        except (OSError, PermissionError) as e:
            self.logger.warning(f"获取文件信息失败 {filepath}: {e}")
            return None

    def start_file_watching(self):
        """启动文件监控"""
        if not WATCHDOG_AVAILABLE:
            self.logger.warning("watchdog 未安装，无法启用文件监控")
            return

        if not self.current_project:
            self.logger.warning("未设置项目，无法启动文件监控")
            return

        if self.observer and self.observer.is_alive():
            self.logger.debug("文件监控已在运行")
            return

        try:
            self.observer = Observer()
            handler = FileChangeHandler(self._on_file_changed)
            self.observer.schedule(handler, self.current_project.path, recursive=True)
            self.observer.start()
            self.logger.info(f"已启动文件监控: {self.current_project.path}")

        except Exception as e:
            self.logger.error(f"启动文件监控失败: {e}")

    def stop_file_watching(self):
        """停止文件监控"""
        if self.observer and self.observer.is_alive():
            self.observer.stop()
            self.observer.join()
            self.logger.info("已停止文件监控")

    def add_change_callback(self, callback: Callable[[str, str], None]):
        """
        添加文件变化回调

        Args:
            callback: 回调函数，参数为(event_type, file_path)
        """
        self.change_callbacks.append(callback)

    def remove_change_callback(self, callback: Callable[[str, str], None]):
        """移除文件变化回调"""
        if callback in self.change_callbacks:
            self.change_callbacks.remove(callback)

    def _on_file_changed(self, event_type: str, file_path: str):
        """文件变化处理"""
        self.logger.debug(f"文件变化: {event_type} - {file_path}")

        # 清除缓存
        with self._lock:
            if file_path in self.file_cache:
                del self.file_cache[file_path]

        # 调用回调函数
        for callback in self.change_callbacks:
            try:
                callback(event_type, file_path)
            except Exception as e:
                self.logger.error(f"文件变化回调执行失败: {e}")

    def get_project_stats(self) -> Dict[str, any]:
        """获取项目统计信息"""
        if not self.current_project:
            return {}

        return {
            'name': self.current_project.name,
            'path': self.current_project.path,
            'total_files': self.current_project.total_files,
            'total_size': self.current_project.total_size,
            'languages': self.current_project.languages,
            'last_analyzed': self.current_project.last_analyzed
        }

    def clear_cache(self):
        """清除文件缓存"""
        with self._lock:
            self.file_cache.clear()
        self.logger.info("已清除文件缓存")

    def get_filtered_files(self, extensions: List[str] = None,
                          max_size: int = None) -> List[FileInfo]:
        """
        获取过滤后的文件列表

        Args:
            extensions: 文件扩展名过滤列表
            max_size: 最大文件大小（字节）

        Returns:
            过滤后的文件信息列表
        """
        if not self.current_project:
            return []

        results = []
        project_path = Path(self.current_project.path)

        for file_info in self.scan_directory(project_path):
            if file_info.is_directory:
                continue

            # 扩展名过滤
            if extensions and file_info.extension not in extensions:
                continue

            # 文件大小过滤
            if max_size and file_info.size > max_size:
                continue

            results.append(file_info)

        return results
