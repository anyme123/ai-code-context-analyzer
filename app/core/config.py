#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置管理模块

负责应用程序配置的加载、保存和管理
支持全局配置和项目特定配置
"""

import os
import yaml
import logging
from pathlib import Path
from typing import Any, Dict, Optional, Union
from copy import deepcopy


class ConfigManager:
    """配置管理器"""
    
    def __init__(self, config_file: Optional[str] = None):
        """
        初始化配置管理器
        
        Args:
            config_file: 配置文件路径，默认为项目根目录下的config.yaml
        """
        self.project_root = Path(__file__).parent.parent.parent
        self.config_file = Path(config_file) if config_file else self.project_root / "config.yaml"
        self.user_config_dir = Path.home() / ".codeanalyzer"
        self.user_config_file = self.user_config_dir / "config.yaml"
        
        # 默认配置
        self.default_config = {
            'application': {
                'language': 'zh_CN',
                'auto_save': True,
                'recent_projects_limit': 10,
                'window_geometry': {
                    'width': 1200,
                    'height': 800,
                    'x': 100,
                    'y': 100
                }
            },
            'performance': {
                'max_file_size': '10MB',
                'max_total_size': '100MB',
                'worker_threads': 4,
                'enable_file_watching': True,
                'cache_enabled': True,
                'cache_size_limit': '50MB'
            },
            'parsing': {
                'ignore_patterns': {
                    'directories': [
                        'node_modules', '__pycache__', '.git', 'build', 'dist',
                        '.vscode', '.idea', 'target', 'bin', 'obj', '.next',
                        '.nuxt', 'vendor', 'third_party'
                    ],
                    'files': [
                        '*.log', '*.tmp', '*.cache', '*.pyc', '*.pyo', '*.class',
                        '*.o', '*.obj', '*.exe', '*.dll', '*.so', '*.dylib',
                        'package-lock.json', 'yarn.lock', 'Pipfile.lock'
                    ]
                },
                'include_extensions': [
                    'py', 'js', 'ts', 'tsx', 'jsx', 'java', 'cpp', 'c', 'h',
                    'hpp', 'cs', 'go', 'rs', 'rb', 'php', 'swift', 'kt',
                    'dart', 'html', 'css', 'scss', 'sass', 'vue', 'svelte',
                    'yml', 'yaml', 'json', 'xml', 'sql', 'sh', 'bash', 'lua', 'r'
                ]
            },
            'export': {
                'default_format': 'llmtxt',
                'output_directory': './exports',
                'auto_open_result': True,
                'include_file_tree': True,
                'include_symbols': True,
                'include_comments': True,
                'include_imports': True,
                'max_file_preview_lines': 1000,
                'timestamp_format': '%Y%m%d_%H%M%S'
            },
            'ui': {
                'file_tree': {
                    'show_hidden_files': False,
                    'lazy_loading': True,
                    'expand_depth': 2
                },
                'preview': {
                    'syntax_highlighting': True,
                    'line_numbers': True,
                    'word_wrap': True
                },
                'dialogs': {
                    'remember_last_directory': True
                }
            }
        }
        
        self.config = deepcopy(self.default_config)
        self.project_configs = {}  # 项目特定配置缓存
        
        # 加载配置
        self._load_config()
    
    def _load_config(self):
        """加载配置文件"""
        try:
            # 加载全局默认配置
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    global_config = yaml.safe_load(f)
                    if global_config:
                        self._merge_config(self.config, global_config)
            
            # 加载用户配置
            if self.user_config_file.exists():
                with open(self.user_config_file, 'r', encoding='utf-8') as f:
                    user_config = yaml.safe_load(f)
                    if user_config:
                        self._merge_config(self.config, user_config)
                        
        except Exception as e:
            logging.warning(f"加载配置文件失败: {e}")
    
    def _merge_config(self, base_config: Dict, new_config: Dict):
        """递归合并配置字典"""
        for key, value in new_config.items():
            if key in base_config and isinstance(base_config[key], dict) and isinstance(value, dict):
                self._merge_config(base_config[key], value)
            else:
                base_config[key] = value
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置值
        
        Args:
            key: 配置键，支持点分隔的嵌套键，如 'application.theme'
            default: 默认值
            
        Returns:
            配置值
        """
        try:
            keys = key.split('.')
            value = self.config
            
            for k in keys:
                if isinstance(value, dict) and k in value:
                    value = value[k]
                else:
                    return default
            
            return value
            
        except Exception:
            return default
    
    def set(self, key: str, value: Any):
        """
        设置配置值
        
        Args:
            key: 配置键，支持点分隔的嵌套键
            value: 配置值
        """
        try:
            keys = key.split('.')
            config = self.config
            
            # 导航到目标位置
            for k in keys[:-1]:
                if k not in config:
                    config[k] = {}
                config = config[k]
            
            # 设置值
            config[keys[-1]] = value
            
        except Exception as e:
            logging.error(f"设置配置值失败: {e}")
    
    def save(self):
        """保存用户配置到用户配置文件"""
        try:
            # 确保用户配置目录存在
            self.user_config_dir.mkdir(parents=True, exist_ok=True)
            
            # 保存配置
            with open(self.user_config_file, 'w', encoding='utf-8') as f:
                yaml.dump(self.config, f, default_flow_style=False, allow_unicode=True)
                
            logging.info(f"配置已保存到: {self.user_config_file}")
            
        except Exception as e:
            logging.error(f"保存配置失败: {e}")
    
    def load_project_config(self, project_path: str) -> Dict:
        """
        加载项目特定配置
        
        Args:
            project_path: 项目路径
            
        Returns:
            项目配置字典
        """
        project_path = Path(project_path)
        config_file = project_path / ".codeanalyzer.yaml"
        
        if str(project_path) in self.project_configs:
            return self.project_configs[str(project_path)]
        
        project_config = {}
        
        if config_file.exists():
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    project_config = yaml.safe_load(f) or {}
                    
            except Exception as e:
                logging.warning(f"加载项目配置失败: {e}")
        
        self.project_configs[str(project_path)] = project_config
        return project_config
    
    def get_project_setting(self, project_path: str, key: str, default: Any = None) -> Any:
        """
        获取项目特定设置
        
        Args:
            project_path: 项目路径
            key: 配置键
            default: 默认值
            
        Returns:
            配置值
        """
        project_config = self.load_project_config(project_path)
        
        # 首先尝试从项目配置获取
        try:
            keys = key.split('.')
            value = project_config
            
            for k in keys:
                if isinstance(value, dict) and k in value:
                    value = value[k]
                else:
                    # 如果项目配置中没有，则从全局配置获取
                    return self.get(key, default)
            
            return value
            
        except Exception:
            return self.get(key, default)
    
    def reset_to_default(self):
        """重置配置为默认值"""
        self.config = deepcopy(self.default_config)
        logging.info("配置已重置为默认值")
    
    def get_recent_projects(self) -> list:
        """获取最近打开的项目列表"""
        return self.get('application.recent_projects', [])
    
    def add_recent_project(self, project_path: str):
        """添加项目到最近打开列表"""
        recent_projects = self.get_recent_projects()
        project_path = str(Path(project_path).resolve())
        
        # 移除已存在的项目路径
        if project_path in recent_projects:
            recent_projects.remove(project_path)
        
        # 添加到列表开头
        recent_projects.insert(0, project_path)
        
        # 限制列表长度
        limit = self.get('application.recent_projects_limit', 10)
        recent_projects = recent_projects[:limit]
        
        self.set('application.recent_projects', recent_projects)
        self.save()
