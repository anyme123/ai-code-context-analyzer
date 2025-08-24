#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
代码解析引擎模块

基于Tree-sitter和tree-sitter-language-pack实现多语言代码解析
支持165+种编程语言的语法分析和符号提取
"""

import os
import re
import chardet
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field

try:
    from tree_sitter_language_pack import get_parser, get_language
    TREE_SITTER_AVAILABLE = True
except ImportError:
    TREE_SITTER_AVAILABLE = False
    logging.warning("tree-sitter-language-pack 未安装，代码解析功能将受限")

from app.utils.logger import LoggerMixin, log_exception, log_performance
from app.core.antlr_analyzer import ANTLRAnalyzer, SemanticInfo, CodeQuality


@dataclass
class CodeSymbol:
    """代码符号信息"""
    type: str  # function, class, method, variable, interface, enum等
    name: str  # 符号名称
    line_start: int  # 起始行号
    line_end: int  # 结束行号
    column_start: int  # 起始列号
    column_end: int  # 结束列号
    raw_type: str  # 原始节点类型
    parent: Optional[str] = None  # 父级符号名称
    parameters: List[str] = field(default_factory=list)  # 函数参数
    return_type: Optional[str] = None  # 返回类型
    docstring: Optional[str] = None  # 文档字符串
    modifiers: List[str] = field(default_factory=list)  # 修饰符（public, private等）


@dataclass
class ImportInfo:
    """导入信息"""
    module: str  # 模块名
    alias: Optional[str] = None  # 别名
    items: List[str] = field(default_factory=list)  # 导入的具体项目
    line_number: int = 0  # 行号


@dataclass
class FileAnalysisResult:
    """文件分析结果"""
    filepath: str
    language: str
    encoding: str
    line_count: int
    symbols: List[CodeSymbol] = field(default_factory=list)
    imports: List[ImportInfo] = field(default_factory=list)
    exports: List[str] = field(default_factory=list)
    comments: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    parse_time: float = 0.0
    # ANTLR深度分析结果
    semantic_info: Optional[SemanticInfo] = None
    code_quality: Optional[CodeQuality] = None


class CodeAnalyzer(LoggerMixin):
    """代码分析器主类"""
    
    # 基于tree-sitter-language-pack支持的语言映射
    SUPPORTED_EXTENSIONS = {
        'py': 'python', 'js': 'javascript', 'ts': 'typescript', 'tsx': 'tsx',
        'jsx': 'javascript', 'html': 'html', 'css': 'css', 'scss': 'scss',
        'sass': 'scss', 'php': 'php', 'java': 'java', 'cpp': 'cpp', 'c': 'c',
        'h': 'c', 'hpp': 'cpp', 'cs': 'csharp', 'go': 'go', 'rs': 'rust',
        'rb': 'ruby', 'swift': 'swift', 'kt': 'kotlin', 'yml': 'yaml',
        'yaml': 'yaml', 'json': 'json', 'xml': 'xml', 'sql': 'sql',
        'sh': 'bash', 'bash': 'bash', 'dart': 'dart', 'vue': 'vue',
        'svelte': 'svelte', 'lua': 'lua', 'r': 'r', 'scala': 'scala',
        'clj': 'clojure', 'elm': 'elm', 'ex': 'elixir', 'exs': 'elixir',
        'erl': 'erlang', 'hrl': 'erlang', 'fs': 'fsharp', 'ml': 'ocaml',
        'mli': 'ocaml', 'hs': 'haskell', 'lhs': 'haskell', 'jl': 'julia',
        'nim': 'nim', 'nims': 'nim', 'pas': 'pascal', 'pp': 'pascal',
        'pl': 'perl', 'pm': 'perl', 'raku': 'raku', 'rakumod': 'raku'
    }
    
    # 符号类型映射（不同语言的节点类型到统一符号类型的映射）
    SYMBOL_TYPE_MAPPING = {
        'python': {
            'function_definition': 'function',
            'class_definition': 'class',
            'async_function_definition': 'async_function',
            'decorated_definition': 'decorated'
        },
        'javascript': {
            'function_declaration': 'function',
            'function_expression': 'function',
            'arrow_function': 'function',
            'class_declaration': 'class',
            'method_definition': 'method',
            'variable_declaration': 'variable'
        },
        'typescript': {
            'function_declaration': 'function',
            'function_expression': 'function',
            'arrow_function': 'function',
            'class_declaration': 'class',
            'interface_declaration': 'interface',
            'type_alias_declaration': 'type',
            'enum_declaration': 'enum',
            'method_definition': 'method'
        },
        'java': {
            'class_declaration': 'class',
            'interface_declaration': 'interface',
            'method_declaration': 'method',
            'constructor_declaration': 'constructor',
            'enum_declaration': 'enum',
            'field_declaration': 'field'
        },
        'cpp': {
            'function_definition': 'function',
            'class_specifier': 'class',
            'struct_specifier': 'struct',
            'enum_specifier': 'enum',
            'namespace_definition': 'namespace'
        },
        'c': {
            'function_definition': 'function',
            'struct_specifier': 'struct',
            'enum_specifier': 'enum',
            'typedef_declaration': 'typedef'
        },
        'go': {
            'function_declaration': 'function',
            'method_declaration': 'method',
            'type_declaration': 'type',
            'var_declaration': 'variable',
            'const_declaration': 'constant'
        },
        'rust': {
            'function_item': 'function',
            'struct_item': 'struct',
            'enum_item': 'enum',
            'trait_item': 'trait',
            'impl_item': 'impl',
            'mod_item': 'module'
        }
    }
    
    def __init__(self, max_workers: int = 4, enable_antlr: bool = True):
        """
        初始化代码分析器

        Args:
            max_workers: 最大工作线程数
            enable_antlr: 是否启用ANTLR深度分析
        """
        self.max_workers = max_workers
        self.parsers = {}  # 缓存解析器实例
        self.languages = {}  # 缓存语言实例
        self.enable_antlr = enable_antlr

        # 初始化ANTLR分析器
        if enable_antlr:
            self.antlr_analyzer = ANTLRAnalyzer()
            if self.antlr_analyzer.is_available():
                self.logger.info("ANTLR深度分析器已启用")
            else:
                self.logger.warning("ANTLR深度分析器不可用")
        else:
            self.antlr_analyzer = None

        if not TREE_SITTER_AVAILABLE:
            self.logger.error("Tree-sitter不可用，请安装 tree-sitter-language-pack")
    
    @log_exception(logging.getLogger(__name__))
    def get_parser_for_file(self, filepath: str) -> Optional[Any]:
        """
        根据文件扩展名获取对应的Tree-sitter解析器
        
        Args:
            filepath: 文件路径
            
        Returns:
            Tree-sitter解析器实例，如果不支持则返回None
        """
        if not TREE_SITTER_AVAILABLE:
            return None
            
        ext = Path(filepath).suffix[1:].lower()
        lang_name = self.SUPPORTED_EXTENSIONS.get(ext)
        
        if not lang_name:
            return None
            
        if lang_name not in self.parsers:
            try:
                self.parsers[lang_name] = get_parser(lang_name)
                self.languages[lang_name] = get_language(lang_name)
                self.logger.debug(f"已加载 {lang_name} 解析器")
            except Exception as e:
                self.logger.warning(f"无法获取{lang_name}解析器: {e}")
                return None
                
        return self.parsers[lang_name]
    
    def detect_encoding(self, filepath: str) -> str:
        """
        检测文件编码
        
        Args:
            filepath: 文件路径
            
        Returns:
            文件编码
        """
        try:
            with open(filepath, 'rb') as f:
                raw_data = f.read(8192)  # 读取前8KB用于编码检测
                result = chardet.detect(raw_data)
                encoding = result['encoding'] or 'utf-8'
                confidence = result['confidence'] or 0.0
                
                # 如果置信度太低，使用utf-8作为默认编码
                if confidence < 0.7:
                    encoding = 'utf-8'
                    
                return encoding
                
        except Exception as e:
            self.logger.warning(f"检测文件编码失败 {filepath}: {e}")
            return 'utf-8'
    
    @log_performance(logging.getLogger(__name__))
    def analyze_file(self, filepath: str) -> Optional[FileAnalysisResult]:
        """
        解析单个文件并返回分析结果
        
        Args:
            filepath: 文件路径
            
        Returns:
            文件分析结果，如果解析失败则返回None
        """
        import time
        start_time = time.time()
        
        try:
            filepath = str(Path(filepath).resolve())
            
            # 检查文件是否存在
            if not os.path.exists(filepath):
                self.logger.error(f"文件不存在: {filepath}")
                return None
            
            # 获取解析器
            parser = self.get_parser_for_file(filepath)
            if not parser:
                # 对于不支持的文件类型，仍然返回基本信息
                return self._create_basic_result(filepath)
            
            # 检测编码并读取文件
            encoding = self.detect_encoding(filepath)
            
            try:
                with open(filepath, 'r', encoding=encoding) as f:
                    content = f.read()
            except UnicodeDecodeError:
                # 如果指定编码失败，尝试utf-8
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        content = f.read()
                    encoding = 'utf-8'
                except UnicodeDecodeError:
                    # 最后尝试忽略错误
                    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                    encoding = 'utf-8'
            
            # 解析文件
            tree = parser.parse(content.encode(encoding))
            
            # 获取语言名称
            ext = Path(filepath).suffix[1:].lower()
            language = self.SUPPORTED_EXTENSIONS.get(ext, 'unknown')
            
            # 创建分析结果
            result = FileAnalysisResult(
                filepath=filepath,
                language=language,
                encoding=encoding,
                line_count=len(content.splitlines()),
                parse_time=time.time() - start_time
            )
            
            # 提取符号
            result.symbols = self.extract_symbols(tree.root_node, content, language)
            
            # 提取导入信息
            result.imports = self.extract_imports(tree.root_node, content, language)
            
            # 提取导出信息
            result.exports = self.extract_exports(tree.root_node, content, language)
            
            # 提取注释
            result.comments = self.extract_comments(content, language)

            # ANTLR深度分析（如果启用）
            if self.enable_antlr and self.antlr_analyzer and self.antlr_analyzer.is_available():
                try:
                    # 语义分析
                    if language == 'python':
                        result.semantic_info = self.antlr_analyzer.analyze_python_semantics(content, filepath)
                    elif language in ['javascript', 'typescript']:
                        result.semantic_info = self.antlr_analyzer.analyze_javascript_semantics(content, filepath)

                    # 代码质量分析
                    result.code_quality = self.antlr_analyzer.analyze_code_quality(content, language, filepath)

                    if result.semantic_info or result.code_quality:
                        self.logger.debug(f"ANTLR深度分析完成: {filepath}")

                except Exception as e:
                    self.logger.warning(f"ANTLR深度分析失败 {filepath}: {e}")

            self.logger.debug(f"成功解析文件: {filepath}, 符号数: {len(result.symbols)}")
            return result
            
        except Exception as e:
            self.logger.error(f"解析文件失败 {filepath}: {e}")
            # 返回包含错误信息的基本结果
            result = self._create_basic_result(filepath)
            result.errors.append(str(e))
            return result
    
    def _create_basic_result(self, filepath: str) -> FileAnalysisResult:
        """创建基本的分析结果（用于不支持的文件类型）"""
        try:
            encoding = self.detect_encoding(filepath)
            with open(filepath, 'r', encoding=encoding, errors='ignore') as f:
                content = f.read()
            
            ext = Path(filepath).suffix[1:].lower()
            language = self.SUPPORTED_EXTENSIONS.get(ext, 'text')
            
            return FileAnalysisResult(
                filepath=filepath,
                language=language,
                encoding=encoding,
                line_count=len(content.splitlines())
            )
        except Exception as e:
            return FileAnalysisResult(
                filepath=filepath,
                language='unknown',
                encoding='utf-8',
                line_count=0,
                errors=[str(e)]
            )

    def extract_symbols(self, node: Any, content: str, language: str) -> List[CodeSymbol]:
        """
        从语法树节点中提取代码符号

        Args:
            node: 语法树根节点
            content: 文件内容
            language: 编程语言

        Returns:
            符号列表
        """
        symbols = []
        symbol_mapping = self.SYMBOL_TYPE_MAPPING.get(language, {})

        def traverse_node(current_node, parent_symbol=None):
            """递归遍历节点"""
            node_type = current_node.type

            if node_type in symbol_mapping:
                symbol = self._extract_symbol_from_node(
                    current_node, content, symbol_mapping[node_type], language, parent_symbol
                )
                if symbol:
                    symbols.append(symbol)
                    # 递归处理子节点，传递当前符号作为父级
                    for child in current_node.children:
                        traverse_node(child, symbol.name)
                else:
                    # 如果符号提取失败，继续处理子节点
                    for child in current_node.children:
                        traverse_node(child, parent_symbol)
            else:
                # 对于非符号节点，继续递归处理子节点
                for child in current_node.children:
                    traverse_node(child, parent_symbol)

        traverse_node(node)
        return symbols

    def _extract_symbol_from_node(self, node: Any, content: str, symbol_type: str,
                                  language: str, parent_symbol: Optional[str] = None) -> Optional[CodeSymbol]:
        """
        从单个节点提取符号信息

        Args:
            node: 语法树节点
            content: 文件内容
            symbol_type: 符号类型
            language: 编程语言
            parent_symbol: 父级符号名称

        Returns:
            符号对象
        """
        try:
            # 获取符号名称
            name = self._get_symbol_name(node, language)
            if not name:
                return None

            # 获取位置信息
            start_point = node.start_point
            end_point = node.end_point

            symbol = CodeSymbol(
                type=symbol_type,
                name=name,
                line_start=start_point[0] + 1,
                line_end=end_point[0] + 1,
                column_start=start_point[1],
                column_end=end_point[1],
                raw_type=node.type,
                parent=parent_symbol
            )

            # 提取额外信息
            if symbol_type in ['function', 'method', 'async_function']:
                symbol.parameters = self._extract_parameters(node, language)
                symbol.return_type = self._extract_return_type(node, language)

            # 提取文档字符串
            symbol.docstring = self._extract_docstring(node, content, language)

            # 提取修饰符
            symbol.modifiers = self._extract_modifiers(node, language)

            return symbol

        except Exception as e:
            self.logger.warning(f"提取符号信息失败: {e}")
            return None

    def _get_symbol_name(self, node: Any, language: str) -> Optional[str]:
        """获取符号名称"""
        try:
            # 尝试通过字段名获取名称节点
            name_node = node.child_by_field_name('name')
            if name_node:
                return name_node.text.decode('utf-8')

            # 对于不同语言的特殊处理
            if language == 'python':
                # Python函数和类定义
                for child in node.children:
                    if child.type == 'identifier':
                        return child.text.decode('utf-8')

            elif language in ['javascript', 'typescript']:
                # JavaScript/TypeScript函数和类
                for child in node.children:
                    if child.type == 'identifier':
                        return child.text.decode('utf-8')

            elif language == 'java':
                # Java类、方法、字段
                for child in node.children:
                    if child.type == 'identifier':
                        return child.text.decode('utf-8')

            return None

        except Exception:
            return None

    def _extract_parameters(self, node: Any, language: str) -> List[str]:
        """提取函数参数"""
        parameters = []
        try:
            # 查找参数列表节点
            params_node = node.child_by_field_name('parameters')
            if not params_node:
                # 尝试查找其他可能的参数节点
                for child in node.children:
                    if 'parameter' in child.type:
                        params_node = child
                        break

            if params_node:
                for child in params_node.children:
                    if child.type == 'identifier':
                        parameters.append(child.text.decode('utf-8'))
                    elif 'parameter' in child.type:
                        # 处理带类型的参数
                        param_name = self._get_symbol_name(child, language)
                        if param_name:
                            parameters.append(param_name)

        except Exception:
            pass

        return parameters

    def _extract_return_type(self, node: Any, language: str) -> Optional[str]:
        """提取返回类型"""
        try:
            # 查找返回类型节点
            return_type_node = node.child_by_field_name('return_type')
            if return_type_node:
                return return_type_node.text.decode('utf-8')

            # 对于TypeScript等强类型语言的特殊处理
            if language in ['typescript', 'java', 'cpp', 'rust']:
                for child in node.children:
                    if 'type' in child.type and child.type != node.type:
                        return child.text.decode('utf-8')

        except Exception:
            pass

        return None

    def _extract_docstring(self, node: Any, content: str, language: str) -> Optional[str]:
        """提取文档字符串"""
        try:
            lines = content.splitlines()
            start_line = node.start_point[0]

            if language == 'python':
                # Python文档字符串通常在函数/类定义后的第一个字符串字面量
                for child in node.children:
                    if child.type == 'block':
                        for grandchild in child.children:
                            if grandchild.type == 'expression_statement':
                                for ggchild in grandchild.children:
                                    if ggchild.type == 'string':
                                        return ggchild.text.decode('utf-8').strip('"\'')

            elif language in ['javascript', 'typescript']:
                # JavaScript/TypeScript JSDoc注释
                if start_line > 0:
                    prev_line = lines[start_line - 1].strip()
                    if prev_line.endswith('*/'):
                        # 查找JSDoc注释块
                        doc_lines = []
                        for i in range(start_line - 1, -1, -1):
                            line = lines[i].strip()
                            if line.startswith('/**'):
                                break
                            if line.startswith('*'):
                                doc_lines.insert(0, line[1:].strip())
                        if doc_lines:
                            return '\n'.join(doc_lines)

        except Exception:
            pass

        return None

    def _extract_modifiers(self, node: Any, language: str) -> List[str]:
        """提取修饰符"""
        modifiers = []
        try:
            # 查找修饰符节点
            for child in node.children:
                if child.type in ['public', 'private', 'protected', 'static', 'final', 'abstract', 'async']:
                    modifiers.append(child.type)
                elif child.type == 'modifiers':
                    for modifier in child.children:
                        if modifier.type != ',':
                            modifiers.append(modifier.type)
        except Exception:
            pass

        return modifiers

    def extract_imports(self, node: Any, content: str, language: str) -> List[ImportInfo]:
        """
        提取导入信息

        Args:
            node: 语法树根节点
            content: 文件内容
            language: 编程语言

        Returns:
            导入信息列表
        """
        imports = []

        def traverse_for_imports(current_node):
            """递归查找导入节点"""
            if self._is_import_node(current_node, language):
                import_info = self._extract_import_info(current_node, language)
                if import_info:
                    imports.append(import_info)

            for child in current_node.children:
                traverse_for_imports(child)

        traverse_for_imports(node)
        return imports

    def _is_import_node(self, node: Any, language: str) -> bool:
        """判断是否为导入节点"""
        import_types = {
            'python': ['import_statement', 'import_from_statement'],
            'javascript': ['import_statement'],
            'typescript': ['import_statement'],
            'java': ['import_declaration'],
            'go': ['import_declaration'],
            'rust': ['use_declaration'],
            'cpp': ['preproc_include'],
            'c': ['preproc_include']
        }

        return node.type in import_types.get(language, [])

    def _extract_import_info(self, node: Any, language: str) -> Optional[ImportInfo]:
        """从导入节点提取导入信息"""
        try:
            if language == 'python':
                return self._extract_python_import(node)
            elif language in ['javascript', 'typescript']:
                return self._extract_js_import(node)
            elif language == 'java':
                return self._extract_java_import(node)
            elif language == 'go':
                return self._extract_go_import(node)
            elif language == 'rust':
                return self._extract_rust_import(node)
            elif language in ['cpp', 'c']:
                return self._extract_c_include(node)
        except Exception as e:
            self.logger.warning(f"提取导入信息失败: {e}")

        return None

    def _extract_python_import(self, node: Any) -> Optional[ImportInfo]:
        """提取Python导入信息"""
        try:
            if node.type == 'import_statement':
                # import module [as alias]
                for child in node.children:
                    if child.type == 'dotted_name':
                        module = child.text.decode('utf-8')
                        return ImportInfo(
                            module=module,
                            line_number=node.start_point[0] + 1
                        )

            elif node.type == 'import_from_statement':
                # from module import item1, item2
                module = None
                items = []

                for child in node.children:
                    if child.type == 'dotted_name' and not module:
                        module = child.text.decode('utf-8')
                    elif child.type == 'import_list':
                        for item_node in child.children:
                            if item_node.type == 'dotted_name':
                                items.append(item_node.text.decode('utf-8'))

                if module:
                    return ImportInfo(
                        module=module,
                        items=items,
                        line_number=node.start_point[0] + 1
                    )
        except Exception:
            pass

        return None

    def _extract_js_import(self, node: Any) -> Optional[ImportInfo]:
        """提取JavaScript/TypeScript导入信息"""
        try:
            # import { item1, item2 } from 'module'
            # import module from 'module'
            module = None
            items = []

            for child in node.children:
                if child.type == 'string':
                    module = child.text.decode('utf-8').strip('"\'')
                elif child.type == 'import_clause':
                    for clause_child in child.children:
                        if clause_child.type == 'identifier':
                            items.append(clause_child.text.decode('utf-8'))
                        elif clause_child.type == 'named_imports':
                            for import_child in clause_child.children:
                                if import_child.type == 'import_specifier':
                                    for spec_child in import_child.children:
                                        if spec_child.type == 'identifier':
                                            items.append(spec_child.text.decode('utf-8'))

            if module:
                return ImportInfo(
                    module=module,
                    items=items,
                    line_number=node.start_point[0] + 1
                )
        except Exception:
            pass

        return None

    def _extract_java_import(self, node: Any) -> Optional[ImportInfo]:
        """提取Java导入信息"""
        try:
            # import package.Class;
            for child in node.children:
                if child.type == 'scoped_identifier':
                    module = child.text.decode('utf-8')
                    return ImportInfo(
                        module=module,
                        line_number=node.start_point[0] + 1
                    )
        except Exception:
            pass

        return None

    def _extract_go_import(self, node: Any) -> Optional[ImportInfo]:
        """提取Go导入信息"""
        try:
            # import "package"
            for child in node.children:
                if child.type == 'interpreted_string_literal':
                    module = child.text.decode('utf-8').strip('"')
                    return ImportInfo(
                        module=module,
                        line_number=node.start_point[0] + 1
                    )
        except Exception:
            pass

        return None

    def _extract_rust_import(self, node: Any) -> Optional[ImportInfo]:
        """提取Rust导入信息"""
        try:
            # use std::collections::HashMap;
            for child in node.children:
                if child.type == 'scoped_identifier':
                    module = child.text.decode('utf-8')
                    return ImportInfo(
                        module=module,
                        line_number=node.start_point[0] + 1
                    )
        except Exception:
            pass

        return None

    def _extract_c_include(self, node: Any) -> Optional[ImportInfo]:
        """提取C/C++包含信息"""
        try:
            # #include <stdio.h> 或 #include "header.h"
            for child in node.children:
                if child.type in ['system_lib_string', 'string_literal']:
                    module = child.text.decode('utf-8').strip('<>"')
                    return ImportInfo(
                        module=module,
                        line_number=node.start_point[0] + 1
                    )
        except Exception:
            pass

        return None

    def extract_exports(self, node: Any, content: str, language: str) -> List[str]:
        """
        提取导出信息

        Args:
            node: 语法树根节点
            content: 文件内容
            language: 编程语言

        Returns:
            导出符号列表
        """
        exports = []

        def traverse_for_exports(current_node):
            """递归查找导出节点"""
            if self._is_export_node(current_node, language):
                export_names = self._extract_export_names(current_node, language)
                exports.extend(export_names)

            for child in current_node.children:
                traverse_for_exports(child)

        traverse_for_exports(node)
        return exports

    def _is_export_node(self, node: Any, language: str) -> bool:
        """判断是否为导出节点"""
        export_types = {
            'javascript': ['export_statement'],
            'typescript': ['export_statement'],
            'python': ['__all__'],  # Python的__all__列表
        }

        return node.type in export_types.get(language, [])

    def _extract_export_names(self, node: Any, language: str) -> List[str]:
        """从导出节点提取导出名称"""
        names = []
        try:
            if language in ['javascript', 'typescript']:
                # export { name1, name2 }
                # export default name
                # export function name() {}
                for child in node.children:
                    if child.type == 'export_clause':
                        for export_child in child.children:
                            if export_child.type == 'export_specifier':
                                for spec_child in export_child.children:
                                    if spec_child.type == 'identifier':
                                        names.append(spec_child.text.decode('utf-8'))
                    elif child.type in ['function_declaration', 'class_declaration']:
                        name = self._get_symbol_name(child, language)
                        if name:
                            names.append(name)
                    elif child.type == 'identifier':
                        names.append(child.text.decode('utf-8'))

        except Exception:
            pass

        return names

    def extract_comments(self, content: str, language: str) -> List[str]:
        """
        提取注释内容

        Args:
            content: 文件内容
            language: 编程语言

        Returns:
            注释列表
        """
        comments = []
        lines = content.splitlines()

        comment_patterns = {
            'python': [r'#.*'],
            'javascript': [r'//.*', r'/\*[\s\S]*?\*/'],
            'typescript': [r'//.*', r'/\*[\s\S]*?\*/'],
            'java': [r'//.*', r'/\*[\s\S]*?\*/'],
            'cpp': [r'//.*', r'/\*[\s\S]*?\*/'],
            'c': [r'/\*[\s\S]*?\*/'],
            'go': [r'//.*', r'/\*[\s\S]*?\*/'],
            'rust': [r'//.*', r'/\*[\s\S]*?\*/'],
            'css': [r'/\*[\s\S]*?\*/'],
            'html': [r'<!--[\s\S]*?-->'],
            'xml': [r'<!--[\s\S]*?-->'],
            'sql': [r'--.*', r'/\*[\s\S]*?\*/'],
            'bash': [r'#.*'],
            'yaml': [r'#.*'],
            'ruby': [r'#.*'],
            'php': [r'//.*', r'/\*[\s\S]*?\*/', r'#.*']
        }

        patterns = comment_patterns.get(language, [])

        try:
            for pattern in patterns:
                matches = re.finditer(pattern, content, re.MULTILINE)
                for match in matches:
                    comment_text = match.group().strip()
                    if comment_text and len(comment_text) > 2:  # 过滤太短的注释
                        comments.append(comment_text)
        except Exception as e:
            self.logger.warning(f"提取注释失败: {e}")

        return comments

    def analyze_project(self, project_path: str, file_patterns: List[str] = None,
                       ignore_patterns: List[str] = None) -> Dict[str, FileAnalysisResult]:
        """
        分析整个项目

        Args:
            project_path: 项目路径
            file_patterns: 包含的文件模式列表
            ignore_patterns: 忽略的文件模式列表

        Returns:
            文件路径到分析结果的映射
        """
        project_path = Path(project_path)
        if not project_path.exists():
            self.logger.error(f"项目路径不存在: {project_path}")
            return {}

        # 获取所有需要分析的文件
        files_to_analyze = self._get_files_to_analyze(
            project_path, file_patterns, ignore_patterns
        )

        self.logger.info(f"开始分析项目: {project_path}, 文件数量: {len(files_to_analyze)}")

        results = {}

        # 使用线程池并行处理文件
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # 提交所有任务
            future_to_file = {
                executor.submit(self.analyze_file, str(file_path)): file_path
                for file_path in files_to_analyze
            }

            # 收集结果
            for future in as_completed(future_to_file):
                file_path = future_to_file[future]
                try:
                    result = future.result()
                    if result:
                        results[str(file_path)] = result
                        self.logger.debug(f"完成分析: {file_path}")
                except Exception as e:
                    self.logger.error(f"分析文件失败 {file_path}: {e}")

        self.logger.info(f"项目分析完成，成功分析 {len(results)} 个文件")
        return results

    def _get_files_to_analyze(self, project_path: Path, file_patterns: List[str] = None,
                             ignore_patterns: List[str] = None) -> List[Path]:
        """获取需要分析的文件列表"""
        files = []

        # 默认包含模式
        if file_patterns is None:
            file_patterns = [f"*.{ext}" for ext in self.SUPPORTED_EXTENSIONS.keys()]

        # 默认忽略模式
        default_ignore = [
            '__pycache__', '.git', 'node_modules', 'build', 'dist',
            '.vscode', '.idea', 'target', 'bin', 'obj', '.next', '.nuxt'
        ]
        if ignore_patterns is None:
            ignore_patterns = default_ignore
        else:
            ignore_patterns.extend(default_ignore)

        def should_ignore(path: Path) -> bool:
            """检查路径是否应该被忽略"""
            path_str = str(path)
            for pattern in ignore_patterns:
                if pattern in path_str or path.name.startswith('.'):
                    return True
            return False

        # 递归遍历项目目录
        for root, dirs, filenames in os.walk(project_path):
            root_path = Path(root)

            # 过滤忽略的目录
            dirs[:] = [d for d in dirs if not should_ignore(root_path / d)]

            for filename in filenames:
                file_path = root_path / filename

                # 检查是否应该忽略
                if should_ignore(file_path):
                    continue

                # 检查文件扩展名
                ext = file_path.suffix[1:].lower()
                if ext in self.SUPPORTED_EXTENSIONS:
                    files.append(file_path)

        return files
