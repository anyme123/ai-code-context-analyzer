#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ANTLR深度分析模块

基于ANTLR4提供更深层次的语义分析和代码理解
作为Tree-sitter的补充分析引擎
"""

import os
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field

try:
    from antlr4 import *
    from antlr4.tree.Trees import Trees
    ANTLR_AVAILABLE = True
except ImportError:
    ANTLR_AVAILABLE = False
    logging.warning("antlr4-python3-runtime 未安装，深度语义分析功能将不可用")

from app.utils.logger import LoggerMixin, log_exception


@dataclass
class SemanticInfo:
    """语义信息类"""
    complexity: int = 0  # 代码复杂度
    depth: int = 0  # 嵌套深度
    dependencies: List[str] = field(default_factory=list)  # 依赖关系
    patterns: List[str] = field(default_factory=list)  # 代码模式
    metrics: Dict[str, Any] = field(default_factory=dict)  # 代码度量


@dataclass
class CodeQuality:
    """代码质量分析结果"""
    maintainability_index: float = 0.0  # 可维护性指数
    cyclomatic_complexity: int = 0  # 圈复杂度
    cognitive_complexity: int = 0  # 认知复杂度
    code_smells: List[str] = field(default_factory=list)  # 代码异味
    suggestions: List[str] = field(default_factory=list)  # 改进建议


class ANTLRAnalyzer(LoggerMixin):
    """ANTLR深度分析器"""
    
    def __init__(self):
        """初始化ANTLR分析器"""
        self.available = ANTLR_AVAILABLE
        if not self.available:
            self.logger.warning("ANTLR运行时不可用，深度分析功能将被禁用")
    
    def is_available(self) -> bool:
        """检查ANTLR是否可用"""
        return self.available
    
    def analyze_python_semantics(self, content: str, filepath: str) -> Optional[SemanticInfo]:
        """
        分析Python代码的语义信息
        
        Args:
            content: 源代码内容
            filepath: 文件路径
            
        Returns:
            语义分析结果
        """
        if not self.available:
            return None
        
        try:
            # 这里可以集成Python的ANTLR语法
            # 由于需要具体的语法文件，这里提供框架实现
            semantic_info = SemanticInfo()
            
            # 分析代码复杂度
            semantic_info.complexity = self._calculate_complexity(content)
            
            # 分析嵌套深度
            semantic_info.depth = self._calculate_nesting_depth(content)
            
            # 识别代码模式
            semantic_info.patterns = self._identify_patterns(content, 'python')
            
            # 计算代码度量
            semantic_info.metrics = self._calculate_metrics(content, 'python')
            
            return semantic_info
            
        except Exception as e:
            self.logger.error(f"Python语义分析失败: {e}")
            return None
    
    def analyze_javascript_semantics(self, content: str, filepath: str) -> Optional[SemanticInfo]:
        """
        分析JavaScript代码的语义信息
        
        Args:
            content: 源代码内容
            filepath: 文件路径
            
        Returns:
            语义分析结果
        """
        if not self.available:
            return None
        
        try:
            semantic_info = SemanticInfo()
            
            # JavaScript特定的语义分析
            semantic_info.complexity = self._calculate_complexity(content)
            semantic_info.depth = self._calculate_nesting_depth(content)
            semantic_info.patterns = self._identify_patterns(content, 'javascript')
            semantic_info.metrics = self._calculate_metrics(content, 'javascript')
            
            return semantic_info
            
        except Exception as e:
            self.logger.error(f"JavaScript语义分析失败: {e}")
            return None
    
    def analyze_code_quality(self, content: str, language: str, filepath: str) -> Optional[CodeQuality]:
        """
        分析代码质量
        
        Args:
            content: 源代码内容
            language: 编程语言
            filepath: 文件路径
            
        Returns:
            代码质量分析结果
        """
        if not self.available:
            return None
        
        try:
            quality = CodeQuality()
            
            # 计算圈复杂度
            quality.cyclomatic_complexity = self._calculate_cyclomatic_complexity(content, language)
            
            # 计算认知复杂度
            quality.cognitive_complexity = self._calculate_cognitive_complexity(content, language)
            
            # 计算可维护性指数
            quality.maintainability_index = self._calculate_maintainability_index(
                content, quality.cyclomatic_complexity
            )
            
            # 检测代码异味
            quality.code_smells = self._detect_code_smells(content, language)
            
            # 生成改进建议
            quality.suggestions = self._generate_suggestions(quality.code_smells, language)
            
            return quality
            
        except Exception as e:
            self.logger.error(f"代码质量分析失败: {e}")
            return None
    
    def _calculate_complexity(self, content: str) -> int:
        """计算代码复杂度（简化实现）"""
        lines = content.splitlines()
        complexity = 0
        
        # 基于关键字计算复杂度
        complexity_keywords = [
            'if', 'elif', 'else', 'for', 'while', 'try', 'except', 'finally',
            'switch', 'case', 'catch', 'do', 'break', 'continue', 'return'
        ]
        
        for line in lines:
            line = line.strip()
            for keyword in complexity_keywords:
                if keyword in line:
                    complexity += 1
        
        return complexity
    
    def _calculate_nesting_depth(self, content: str) -> int:
        """计算最大嵌套深度"""
        lines = content.splitlines()
        max_depth = 0
        current_depth = 0
        
        for line in lines:
            stripped = line.strip()
            if not stripped or stripped.startswith('#') or stripped.startswith('//'):
                continue
            
            # 简化的缩进检测
            indent = len(line) - len(line.lstrip())
            if indent > 0:
                current_depth = indent // 4  # 假设4空格缩进
                max_depth = max(max_depth, current_depth)
        
        return max_depth
    
    def _identify_patterns(self, content: str, language: str) -> List[str]:
        """识别代码模式"""
        patterns = []
        
        # 设计模式检测
        pattern_indicators = {
            'singleton': ['__new__', 'instance', 'getInstance'],
            'factory': ['create', 'factory', 'Factory'],
            'observer': ['notify', 'subscribe', 'observer'],
            'decorator': ['@', 'decorator', 'wrapper'],
            'strategy': ['strategy', 'algorithm', 'execute'],
            'mvc': ['model', 'view', 'controller'],
            'async': ['async', 'await', 'Promise', 'callback']
        }
        
        content_lower = content.lower()
        for pattern, indicators in pattern_indicators.items():
            if any(indicator.lower() in content_lower for indicator in indicators):
                patterns.append(pattern)
        
        return patterns
    
    def _calculate_metrics(self, content: str, language: str) -> Dict[str, Any]:
        """计算代码度量"""
        lines = content.splitlines()
        
        metrics = {
            'total_lines': len(lines),
            'code_lines': 0,
            'comment_lines': 0,
            'blank_lines': 0,
            'function_count': 0,
            'class_count': 0
        }
        
        comment_prefixes = {
            'python': ['#'],
            'javascript': ['//', '/*'],
            'java': ['//', '/*'],
            'cpp': ['//', '/*'],
            'c': ['//', '/*']
        }
        
        prefixes = comment_prefixes.get(language, ['#', '//'])
        
        for line in lines:
            stripped = line.strip()
            if not stripped:
                metrics['blank_lines'] += 1
            elif any(stripped.startswith(prefix) for prefix in prefixes):
                metrics['comment_lines'] += 1
            else:
                metrics['code_lines'] += 1
                
                # 简单的函数和类计数
                if 'def ' in stripped or 'function ' in stripped:
                    metrics['function_count'] += 1
                if 'class ' in stripped:
                    metrics['class_count'] += 1
        
        return metrics
    
    def _calculate_cyclomatic_complexity(self, content: str, language: str) -> int:
        """计算圈复杂度"""
        # 简化的圈复杂度计算
        decision_points = [
            'if', 'elif', 'else if', 'for', 'while', 'case', 'catch',
            '&&', '||', '?', 'and', 'or'
        ]
        
        complexity = 1  # 基础复杂度
        content_lower = content.lower()
        
        for point in decision_points:
            complexity += content_lower.count(point)
        
        return complexity
    
    def _calculate_cognitive_complexity(self, content: str, language: str) -> int:
        """计算认知复杂度"""
        # 认知复杂度考虑嵌套和控制流
        cognitive_complexity = 0
        nesting_level = 0
        
        lines = content.splitlines()
        for line in lines:
            stripped = line.strip().lower()
            
            # 增加嵌套级别的结构
            if any(keyword in stripped for keyword in ['if', 'for', 'while', 'try']):
                cognitive_complexity += 1 + nesting_level
                nesting_level += 1
            elif any(keyword in stripped for keyword in ['elif', 'else', 'except']):
                cognitive_complexity += 1
            elif any(keyword in stripped for keyword in ['break', 'continue']):
                cognitive_complexity += 1
        
        return cognitive_complexity
    
    def _calculate_maintainability_index(self, content: str, cyclomatic_complexity: int) -> float:
        """计算可维护性指数"""
        lines = len(content.splitlines())
        
        # 简化的可维护性指数计算
        # MI = 171 - 5.2 * ln(Halstead Volume) - 0.23 * (Cyclomatic Complexity) - 16.2 * ln(Lines of Code)
        
        if lines == 0:
            return 0.0
        
        import math
        
        # 简化计算，实际应该使用Halstead度量
        halstead_volume = lines * 2  # 简化估算
        
        try:
            mi = 171 - 5.2 * math.log(halstead_volume) - 0.23 * cyclomatic_complexity - 16.2 * math.log(lines)
            return max(0.0, min(100.0, mi))  # 限制在0-100范围内
        except (ValueError, ZeroDivisionError):
            return 50.0  # 默认中等可维护性
    
    def _detect_code_smells(self, content: str, language: str) -> List[str]:
        """检测代码异味"""
        smells = []
        lines = content.splitlines()
        
        # 长方法检测
        if len(lines) > 50:
            smells.append("长方法：方法行数过多，建议拆分")
        
        # 长参数列表检测
        for line in lines:
            if 'def ' in line or 'function ' in line:
                param_count = line.count(',') + 1 if '(' in line and ')' in line else 0
                if param_count > 5:
                    smells.append("长参数列表：参数过多，考虑使用对象封装")
        
        # 重复代码检测（简化）
        line_counts = {}
        for line in lines:
            stripped = line.strip()
            if len(stripped) > 10:  # 忽略短行
                line_counts[stripped] = line_counts.get(stripped, 0) + 1
        
        duplicates = [line for line, count in line_counts.items() if count > 2]
        if duplicates:
            smells.append(f"重复代码：发现{len(duplicates)}行重复代码")
        
        # 深度嵌套检测
        max_depth = self._calculate_nesting_depth(content)
        if max_depth > 4:
            smells.append(f"深度嵌套：最大嵌套深度{max_depth}，建议重构")
        
        return smells
    
    def _generate_suggestions(self, code_smells: List[str], language: str) -> List[str]:
        """根据代码异味生成改进建议"""
        suggestions = []
        
        for smell in code_smells:
            if "长方法" in smell:
                suggestions.append("将长方法拆分为多个小方法，每个方法只负责一个功能")
            elif "长参数列表" in smell:
                suggestions.append("使用参数对象或配置类来减少参数数量")
            elif "重复代码" in smell:
                suggestions.append("提取重复代码到公共方法或工具类中")
            elif "深度嵌套" in smell:
                suggestions.append("使用早期返回、提取方法等技术减少嵌套深度")
        
        # 通用建议
        if not suggestions:
            suggestions.append("代码质量良好，继续保持良好的编程习惯")
        
        return suggestions
