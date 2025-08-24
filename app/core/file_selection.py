#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文件选择状态管理模块

负责管理文件和文件夹的选择状态，支持层级联动和状态持久化
"""

from typing import Dict, Set, List, Optional, Tuple, Any
from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum
import json
import logging
import re
from threading import Lock

from app.utils.logger import LoggerMixin


class SelectionState(Enum):
    """选择状态枚举"""
    UNCHECKED = 0      # 未选中
    CHECKED = 1        # 选中
    PARTIAL = 2        # 部分选中（用于文件夹）


@dataclass
class SelectionInfo:
    """选择信息类"""
    path: str
    state: SelectionState = SelectionState.UNCHECKED
    is_directory: bool = False
    children: Set[str] = field(default_factory=set)
    parent: Optional[str] = None


@dataclass
class SelectionStats:
    """选择统计信息"""
    total_files: int = 0
    selected_files: int = 0
    total_directories: int = 0
    selected_directories: int = 0
    total_size: int = 0
    selected_size: int = 0
    filtered_files: int = 0  # 被过滤的文件数量
    code_files: int = 0      # 代码文件数量





class FileSelectionManager(LoggerMixin):
    """文件选择状态管理器"""
    
    def __init__(self, config_manager=None):
        """
        初始化文件选择管理器

        Args:
            config_manager: 配置管理器实例
        """
        super().__init__()
        self.config_manager = config_manager
        self._lock = Lock()

        # 选择状态存储
        self._selections: Dict[str, SelectionInfo] = {}

        # 项目路径
        self._project_path: Optional[str] = None

        # 文件大小缓存
        self._file_sizes: Dict[str, int] = {}
        
    def set_project(self, project_path: str):
        """
        设置当前项目
        
        Args:
            project_path: 项目路径
        """
        with self._lock:
            self._project_path = str(Path(project_path).resolve())
            self._selections.clear()
            self._file_sizes.clear()
            self.logger.info(f"设置项目路径: {self._project_path}")
    
    def add_file(self, file_path: str, is_directory: bool = False, 
                 file_size: int = 0, parent_path: Optional[str] = None):
        """
        添加文件到选择管理器
        
        Args:
            file_path: 文件路径
            is_directory: 是否为目录
            file_size: 文件大小（字节）
            parent_path: 父目录路径
        """
        with self._lock:
            normalized_path = str(Path(file_path).resolve())
            
            if normalized_path not in self._selections:
                self._selections[normalized_path] = SelectionInfo(
                    path=normalized_path,
                    state=SelectionState.CHECKED,  # 默认选中
                    is_directory=is_directory,
                    parent=parent_path
                )
                
                # 缓存文件大小
                if not is_directory:
                    self._file_sizes[normalized_path] = file_size
                
                # 更新父目录的子项列表
                if parent_path:
                    parent_normalized = str(Path(parent_path).resolve())
                    if parent_normalized in self._selections:
                        self._selections[parent_normalized].children.add(normalized_path)
                
                self.logger.debug(f"添加文件: {normalized_path}")
    
    def set_selection_state(self, file_path: str, state: SelectionState,
                           update_hierarchy: bool = True):
        """
        设置文件选择状态

        Args:
            file_path: 文件路径
            state: 选择状态
            update_hierarchy: 是否更新层级关系
        """
        with self._lock:
            normalized_path = str(Path(file_path).resolve())

            if normalized_path not in self._selections:
                # 静默处理不存在的文件，避免过多警告
                return

            old_state = self._selections[normalized_path].state
            self._selections[normalized_path].state = state

            if update_hierarchy and old_state != state:
                self._update_hierarchy(normalized_path)

            self.logger.debug(f"设置选择状态: {normalized_path} -> {state}")
    
    def get_selection_state(self, file_path: str) -> SelectionState:
        """
        获取文件选择状态
        
        Args:
            file_path: 文件路径
            
        Returns:
            选择状态
        """
        with self._lock:
            normalized_path = str(Path(file_path).resolve())
            if normalized_path in self._selections:
                return self._selections[normalized_path].state
            return SelectionState.UNCHECKED
    
    def is_selected(self, file_path: str) -> bool:
        """
        检查文件是否被选中
        
        Args:
            file_path: 文件路径
            
        Returns:
            是否被选中
        """
        state = self.get_selection_state(file_path)
        return state == SelectionState.CHECKED
    
    def get_selected_files(self) -> List[str]:
        """
        获取所有选中的文件路径
        
        Returns:
            选中的文件路径列表
        """
        with self._lock:
            selected = []
            for path, info in self._selections.items():
                if info.state == SelectionState.CHECKED and not info.is_directory:
                    selected.append(path)
            return selected
    
    def get_selected_directories(self) -> List[str]:
        """
        获取所有选中的目录路径
        
        Returns:
            选中的目录路径列表
        """
        with self._lock:
            selected = []
            for path, info in self._selections.items():
                if info.state == SelectionState.CHECKED and info.is_directory:
                    selected.append(path)
            return selected
    
    def get_selection_stats(self) -> SelectionStats:
        """
        获取选择统计信息
        
        Returns:
            选择统计信息
        """
        with self._lock:
            stats = SelectionStats()
            
            for path, info in self._selections.items():
                if info.is_directory:
                    stats.total_directories += 1
                    if info.state == SelectionState.CHECKED:
                        stats.selected_directories += 1
                else:
                    stats.total_files += 1
                    file_size = self._file_sizes.get(path, 0)
                    stats.total_size += file_size
                    
                    if info.state == SelectionState.CHECKED:
                        stats.selected_files += 1
                        stats.selected_size += file_size
            
            return stats
    
    def select_all(self):
        """选择所有文件和目录"""
        with self._lock:
            for path in self._selections:
                self._selections[path].state = SelectionState.CHECKED
            self.logger.info("已选择所有文件")
    
    def deselect_all(self):
        """取消选择所有文件和目录"""
        with self._lock:
            for path in self._selections:
                self._selections[path].state = SelectionState.UNCHECKED
            self.logger.info("已取消选择所有文件")
    
    def invert_selection(self):
        """反选所有文件和目录"""
        with self._lock:
            for path, info in self._selections.items():
                if info.state == SelectionState.CHECKED:
                    info.state = SelectionState.UNCHECKED
                elif info.state == SelectionState.UNCHECKED:
                    info.state = SelectionState.CHECKED
                # PARTIAL状态保持不变
            
            # 重新计算层级状态
            self._recalculate_hierarchy()
            self.logger.info("已反选所有文件")
    
    def _update_hierarchy(self, changed_path: str):
        """
        更新层级关系
        
        Args:
            changed_path: 发生变化的路径
        """
        info = self._selections[changed_path]
        
        # 如果是目录，更新所有子项
        if info.is_directory:
            self._update_children(changed_path, info.state)
        
        # 更新父目录状态
        self._update_parent(changed_path)
    
    def _update_children(self, directory_path: str, state: SelectionState):
        """
        更新子项状态
        
        Args:
            directory_path: 目录路径
            state: 新状态
        """
        if state == SelectionState.PARTIAL:
            return  # 部分选中状态不传播给子项
        
        info = self._selections[directory_path]
        for child_path in info.children:
            if child_path in self._selections:
                self._selections[child_path].state = state
                # 递归更新子目录
                if self._selections[child_path].is_directory:
                    self._update_children(child_path, state)
    
    def _update_parent(self, child_path: str):
        """
        更新父目录状态
        
        Args:
            child_path: 子项路径
        """
        info = self._selections[child_path]
        if not info.parent or info.parent not in self._selections:
            return
        
        parent_info = self._selections[info.parent]
        if not parent_info.is_directory:
            return
        
        # 检查所有子项的状态
        checked_count = 0
        unchecked_count = 0
        partial_count = 0
        
        for child in parent_info.children:
            if child in self._selections:
                child_state = self._selections[child].state
                if child_state == SelectionState.CHECKED:
                    checked_count += 1
                elif child_state == SelectionState.UNCHECKED:
                    unchecked_count += 1
                else:
                    partial_count += 1
        
        # 确定父目录状态
        total_children = len(parent_info.children)
        if checked_count == total_children:
            new_state = SelectionState.CHECKED
        elif unchecked_count == total_children:
            new_state = SelectionState.UNCHECKED
        else:
            new_state = SelectionState.PARTIAL
        
        if parent_info.state != new_state:
            parent_info.state = new_state
            # 递归更新上级父目录
            self._update_parent(info.parent)
    
    def _recalculate_hierarchy(self):
        """重新计算整个层级结构的状态"""
        # 从叶子节点开始向上更新
        leaf_nodes = [path for path, info in self._selections.items()
                     if not info.children or not info.is_directory]

        for leaf_path in leaf_nodes:
            self._update_parent(leaf_path)

    def save_selection_state(self, project_path: str) -> bool:
        """
        保存选择状态到项目配置

        Args:
            project_path: 项目路径

        Returns:
            是否保存成功
        """
        try:
            with self._lock:
                if not self.config_manager:
                    self.logger.warning("配置管理器未设置，无法保存选择状态")
                    return False

                # 准备保存的数据
                selection_data = {}
                for path, info in self._selections.items():
                    # 只保存非默认状态的项目
                    if info.state != SelectionState.CHECKED:
                        # 使用相对路径保存
                        try:
                            relative_path = str(Path(path).relative_to(self._project_path))
                            selection_data[relative_path] = {
                                'state': info.state.value,
                                'is_directory': info.is_directory
                            }
                        except ValueError:
                            # 路径不在项目目录中，使用绝对路径
                            selection_data[path] = {
                                'state': info.state.value,
                                'is_directory': info.is_directory
                            }

                # 保存到项目配置
                config_key = f'projects.{Path(project_path).name}.file_selection'
                self.config_manager.set(config_key, selection_data)
                self.config_manager.save()

                self.logger.info(f"已保存文件选择状态: {len(selection_data)} 项")
                return True

        except Exception as e:
            self.logger.error(f"保存选择状态失败: {e}")
            return False

    def load_selection_state(self, project_path: str) -> bool:
        """
        从项目配置加载选择状态

        Args:
            project_path: 项目路径

        Returns:
            是否加载成功
        """
        try:
            with self._lock:
                if not self.config_manager:
                    self.logger.warning("配置管理器未设置，无法加载选择状态")
                    return False

                # 从项目配置加载
                config_key = f'projects.{Path(project_path).name}.file_selection'
                selection_data = self.config_manager.get(config_key, {})

                if not selection_data:
                    self.logger.info("未找到保存的文件选择状态")
                    return True

                # 恢复选择状态
                restored_count = 0
                for relative_path, data in selection_data.items():
                    try:
                        # 转换为绝对路径
                        if Path(relative_path).is_absolute():
                            full_path = relative_path
                        else:
                            full_path = str(Path(self._project_path) / relative_path)

                        # 检查文件是否仍然存在
                        if Path(full_path).exists() and full_path in self._selections:
                            state = SelectionState(data['state'])
                            self._selections[full_path].state = state
                            restored_count += 1

                    except (ValueError, KeyError) as e:
                        self.logger.warning(f"恢复选择状态失败 {relative_path}: {e}")

                # 重新计算层级状态
                self._recalculate_hierarchy()

                self.logger.info(f"已恢复文件选择状态: {restored_count} 项")
                return True

        except Exception as e:
            self.logger.error(f"加载选择状态失败: {e}")
            return False

    def reset_to_default(self):
        """重置为默认选择状态（全选）"""
        with self._lock:
            for path in self._selections:
                self._selections[path].state = SelectionState.CHECKED
            self.logger.info("已重置为默认选择状态")

    def get_selection_summary(self) -> str:
        """
        获取选择状态摘要

        Returns:
            选择状态摘要字符串
        """
        stats = self.get_selection_stats()

        summary_parts = []
        if stats.selected_files > 0:
            summary_parts.append(f"{stats.selected_files}/{stats.total_files} 个文件")

        if stats.selected_directories > 0:
            summary_parts.append(f"{stats.selected_directories}/{stats.total_directories} 个文件夹")

        if stats.selected_size > 0:
            size_mb = stats.selected_size / (1024 * 1024)
            summary_parts.append(f"{size_mb:.1f}MB")

        return "已选择: " + ", ".join(summary_parts) if summary_parts else "未选择任何文件"

    def _should_exclude_file(self, file_path: str) -> bool:
        """
        判断文件是否应该被排除（基于现有配置）

        Args:
            file_path: 文件路径

        Returns:
            True if file should be excluded, False otherwise
        """
        if not self.config_manager:
            return False

        path_obj = Path(file_path)
        filename = path_obj.name
        extension = path_obj.suffix.lstrip('.')  # 移除开头的点

        # 获取配置中的忽略模式
        ignore_files = self.config_manager.get('parsing.ignore_patterns.files', [])
        include_extensions = self.config_manager.get('parsing.include_extensions', [])

        # 检查文件名是否匹配忽略模式
        import fnmatch
        for pattern in ignore_files:
            if fnmatch.fnmatch(filename, pattern):
                return True

        # 检查扩展名是否在包含列表中
        if extension and extension not in include_extensions:
            # 特殊处理：总是包含重要文件
            important_files = {
                'README', 'README.md', 'README.txt', 'README.rst',
                'LICENSE', 'LICENSE.md', 'LICENSE.txt',
                'CHANGELOG', 'CHANGELOG.md', 'CHANGELOG.txt',
                'CONTRIBUTING', 'CONTRIBUTING.md',
                'Makefile', 'makefile', 'Dockerfile', 'docker-compose.yml',
                'requirements.txt', 'setup.py', 'setup.cfg', 'pyproject.toml',
                'package.json', 'tsconfig.json', 'webpack.config.js',
                'pom.xml', 'build.gradle', 'Cargo.toml'
            }
            if filename not in important_files:
                return True

        return False

    def _should_exclude_directory(self, dir_path: str) -> bool:
        """
        判断目录是否应该被排除（基于现有配置）

        Args:
            dir_path: 目录路径

        Returns:
            True if directory should be excluded, False otherwise
        """
        if not self.config_manager:
            return False

        path_obj = Path(dir_path)
        dirname = path_obj.name

        # 获取配置中的忽略目录
        ignore_directories = self.config_manager.get('parsing.ignore_patterns.directories', [])

        # 检查目录名是否在忽略列表中
        return dirname in ignore_directories

    def _is_code_file(self, file_path: str) -> bool:
        """
        判断是否为代码文件（基于现有配置）

        Args:
            file_path: 文件路径

        Returns:
            是否为代码文件
        """
        if not self.config_manager:
            return True

        path_obj = Path(file_path)
        extension = path_obj.suffix.lstrip('.')  # 移除开头的点
        filename = path_obj.name

        # 重要文件总是被认为是代码文件
        important_files = {
            'README', 'README.md', 'README.txt', 'README.rst',
            'LICENSE', 'LICENSE.md', 'LICENSE.txt',
            'CHANGELOG', 'CHANGELOG.md', 'CHANGELOG.txt',
            'CONTRIBUTING', 'CONTRIBUTING.md',
            'Makefile', 'makefile', 'Dockerfile', 'docker-compose.yml',
            'requirements.txt', 'setup.py', 'setup.cfg', 'pyproject.toml',
            'package.json', 'tsconfig.json', 'webpack.config.js',
            'pom.xml', 'build.gradle', 'Cargo.toml'
        }
        if filename in important_files:
            return True

        # 检查扩展名是否在包含列表中
        include_extensions = self.config_manager.get('parsing.include_extensions', [])
        return extension in include_extensions

    def smart_select_code_files(self) -> Tuple[int, int]:
        """
        智能选择代码文件，排除非代码文件

        Returns:
            Tuple[selected_count, filtered_count]: 选中的文件数和被过滤的文件数
        """
        with self._lock:
            selected_count = 0
            filtered_count = 0

            for path, info in self._selections.items():
                if info.is_directory:
                    # 对于目录，检查是否应该排除
                    if self._should_exclude_directory(path):
                        info.state = SelectionState.UNCHECKED
                        filtered_count += 1
                    else:
                        info.state = SelectionState.CHECKED
                        selected_count += 1
                else:
                    # 对于文件，检查是否应该排除
                    if self._should_exclude_file(path):
                        info.state = SelectionState.UNCHECKED
                        filtered_count += 1
                    else:
                        info.state = SelectionState.CHECKED
                        selected_count += 1

            # 重新计算层级状态
            self._recalculate_hierarchy()

            self.logger.info(f"智能选择完成: 选中 {selected_count} 个项目，过滤 {filtered_count} 个项目")
            return selected_count, filtered_count

    def get_smart_selection_stats(self) -> SelectionStats:
        """
        获取智能选择统计信息

        Returns:
            包含过滤信息的选择统计
        """
        with self._lock:
            stats = SelectionStats()

            for path, info in self._selections.items():
                if info.is_directory:
                    stats.total_directories += 1
                    if info.state == SelectionState.CHECKED:
                        stats.selected_directories += 1
                else:
                    stats.total_files += 1
                    file_size = self._file_sizes.get(path, 0)
                    stats.total_size += file_size

                    if info.state == SelectionState.CHECKED:
                        stats.selected_files += 1
                        stats.selected_size += file_size

                        # 统计代码文件
                        if self._is_code_file(path):
                            stats.code_files += 1
                    else:
                        # 统计被过滤的文件
                        if self._should_exclude_file(path):
                            stats.filtered_files += 1

            return stats

    def get_smart_selection_summary(self) -> str:
        """
        获取智能选择摘要信息

        Returns:
            智能选择摘要字符串
        """
        stats = self.get_smart_selection_stats()

        summary_parts = []
        if stats.selected_files > 0:
            summary_parts.append(f"{stats.selected_files} 个文件")

        if stats.code_files > 0:
            summary_parts.append(f"其中 {stats.code_files} 个代码文件")

        if stats.filtered_files > 0:
            summary_parts.append(f"已过滤 {stats.filtered_files} 个非代码文件")

        if stats.selected_size > 0:
            size_mb = stats.selected_size / (1024 * 1024)
            summary_parts.append(f"{size_mb:.1f}MB")

        return "已选择: " + ", ".join(summary_parts) if summary_parts else "未选择任何文件"

    def add_ignore_pattern(self, pattern_type: str, pattern: str):
        """
        添加忽略模式到现有配置

        Args:
            pattern_type: 模式类型 ('directory', 'file', 'extension')
            pattern: 模式值
        """
        if not self.config_manager:
            return

        with self._lock:
            try:
                if pattern_type == 'directory':
                    directories = self.config_manager.get('parsing.ignore_patterns.directories', [])
                    if pattern not in directories:
                        directories.append(pattern)
                        self.config_manager.set('parsing.ignore_patterns.directories', directories)
                elif pattern_type == 'file':
                    files = self.config_manager.get('parsing.ignore_patterns.files', [])
                    if pattern not in files:
                        files.append(pattern)
                        self.config_manager.set('parsing.ignore_patterns.files', files)
                elif pattern_type == 'extension':
                    extensions = self.config_manager.get('parsing.include_extensions', [])
                    if pattern not in extensions:
                        extensions.append(pattern)
                        self.config_manager.set('parsing.include_extensions', extensions)

                self.config_manager.save()
                self.logger.info(f"添加忽略模式: {pattern_type} = {pattern}")
            except Exception as e:
                self.logger.error(f"添加忽略模式失败: {e}")

    def remove_ignore_pattern(self, pattern_type: str, pattern: str):
        """
        从现有配置中移除忽略模式

        Args:
            pattern_type: 模式类型 ('directory', 'file', 'extension')
            pattern: 模式值
        """
        if not self.config_manager:
            return

        with self._lock:
            try:
                if pattern_type == 'directory':
                    directories = self.config_manager.get('parsing.ignore_patterns.directories', [])
                    if pattern in directories:
                        directories.remove(pattern)
                        self.config_manager.set('parsing.ignore_patterns.directories', directories)
                elif pattern_type == 'file':
                    files = self.config_manager.get('parsing.ignore_patterns.files', [])
                    if pattern in files:
                        files.remove(pattern)
                        self.config_manager.set('parsing.ignore_patterns.files', files)
                elif pattern_type == 'extension':
                    extensions = self.config_manager.get('parsing.include_extensions', [])
                    if pattern in extensions:
                        extensions.remove(pattern)
                        self.config_manager.set('parsing.include_extensions', extensions)

                self.config_manager.save()
                self.logger.info(f"移除忽略模式: {pattern_type} = {pattern}")
            except Exception as e:
                self.logger.error(f"移除忽略模式失败: {e}")
