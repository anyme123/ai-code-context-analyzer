#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
代码导出系统模块

支持多种AI友好的导出格式：
- llmtxt: LLM训练友好的文本格式
- repo_map: 仓库结构映射格式（参考aider项目）
- custom: 自定义模板导出
"""

import json
import yaml
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any, Union
from dataclasses import asdict

from app.core.analyzer import FileAnalysisResult, CodeSymbol
from app.utils.logger import LoggerMixin, log_exception, log_performance


class ExportTemplate:
    """导出模板类"""
    
    def __init__(self, name: str, template_content: str, description: str = ""):
        self.name = name
        self.template_content = template_content
        self.description = description
    
    def render(self, context: Dict[str, Any]) -> str:
        """渲染模板"""
        try:
            # 简单的模板变量替换
            result = self.template_content
            for key, value in context.items():
                placeholder = f"{{{{{key}}}}}"
                result = result.replace(placeholder, str(value))
            return result
        except Exception as e:
            raise ValueError(f"模板渲染失败: {e}")


class CodeExporter(LoggerMixin):
    """代码导出器主类"""
    
    def __init__(self, config_manager=None):
        """
        初始化导出器
        
        Args:
            config_manager: 配置管理器实例
        """
        self.config_manager = config_manager
        self.templates = {}
        self._load_default_templates()
    
    def _load_default_templates(self):
        """加载默认导出模板"""
        # LLM文本格式模板
        llm_template = """# {{project_name}} - 代码分析结果

**分析时间**: {{analysis_time}}
**文件总数**: {{total_files}}
**代码行数**: {{total_lines}}

## 项目文件结构

{{file_tree}}

## 文件详细内容

{{file_contents}}
"""
        
        # 仓库映射模板
        repo_map_template = """{
  "project_name": "{{project_name}}",
  "analysis_time": "{{analysis_time}}",
  "total_files": {{total_files}},
  "total_lines": {{total_lines}},
  "files": {{files_json}}
}"""
        
        # 符号摘要模板
        symbol_summary_template = """# {{project_name}} - 符号摘要

{{symbol_summary}}
"""
        
        self.templates = {
            'llmtxt': ExportTemplate('llmtxt', llm_template, 'LLM训练友好的文本格式'),
            'repo_map': ExportTemplate('repo_map', repo_map_template, '仓库结构映射JSON格式'),
            'symbol_summary': ExportTemplate('symbol_summary', symbol_summary_template, '符号摘要格式')
        }
    
    @log_performance(LoggerMixin().logger)
    def export_to_llmtxt(self, analysis_results: Dict[str, FileAnalysisResult], 
                        project_name: str, output_dir: str, 
                        include_options: Dict[str, bool] = None) -> str:
        """
        导出为LLM训练友好的文本格式
        
        Args:
            analysis_results: 分析结果字典
            project_name: 项目名称
            output_dir: 输出目录
            include_options: 包含选项配置
            
        Returns:
            导出文件路径
        """
        if include_options is None:
            include_options = {
                'file_tree': True,
                'symbols': True,
                'comments': True,
                'imports': True,
                'source_code': True
            }
        
        timestamp = datetime.now().strftime(
            self.config_manager.get('export.timestamp_format', '%Y%m%d_%H%M%S') 
            if self.config_manager else '%Y%m%d_%H%M%S'
        )
        filename = f"{timestamp}_{project_name}_llm.txt"
        output_path = Path(output_dir) / filename
        
        # 确保输出目录存在
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                # 写入项目头信息
                self._write_project_header(f, project_name, analysis_results)
                
                # 写入文件树结构
                if include_options.get('file_tree', True):
                    f.write("\n## 项目文件结构\n\n")
                    self._write_file_tree(f, analysis_results.keys())
                
                # 写入符号摘要
                if include_options.get('symbols', True):
                    f.write("\n## 符号摘要\n\n")
                    self._write_symbol_summary(f, analysis_results)
                
                # 写入导入关系
                if include_options.get('imports', True):
                    f.write("\n## 导入关系\n\n")
                    self._write_import_summary(f, analysis_results)
                
                # 写入每个文件的详细内容
                if include_options.get('source_code', True):
                    f.write("\n## 文件详细内容\n\n")
                    for filepath, analysis in analysis_results.items():
                        self._write_file_content(f, filepath, analysis, include_options)
            
            self.logger.info(f"LLM文本格式导出完成: {output_path}")
            return str(output_path)

        except Exception as e:
            self.logger.error(f"LLM文本格式导出失败: {e}")
            raise

    @log_performance(LoggerMixin().logger)
    def export_markdown(self, analysis_results: Dict[str, FileAnalysisResult],
                       project_name: str, output_dir: str,
                       include_options: Dict[str, bool] = None) -> str:
        """
        导出为Markdown格式

        Args:
            analysis_results: 分析结果字典
            project_name: 项目名称
            output_dir: 输出目录
            include_options: 包含选项配置

        Returns:
            导出文件路径
        """
        if include_options is None:
            include_options = {
                'file_tree': True,
                'symbols': True,
                'comments': True,
                'imports': True,
                'source_code': True,
                'statistics': True,
                'quality_analysis': True
            }

        timestamp = datetime.now().strftime(
            self.config_manager.get('export.timestamp_format', '%Y%m%d_%H%M%S')
            if self.config_manager else '%Y%m%d_%H%M%S'
        )
        filename = f"{timestamp}_{project_name}_analysis.md"
        output_path = Path(output_dir) / filename

        # 确保输出目录存在
        output_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                # 写入Markdown头信息
                self._write_markdown_header(f, project_name, analysis_results)

                # 写入项目统计
                if include_options.get('statistics', True):
                    self._write_markdown_statistics(f, analysis_results)

                # 写入文件树结构
                if include_options.get('file_tree', True):
                    f.write("\n## 📁 项目文件结构\n\n")
                    self._write_markdown_file_tree(f, analysis_results.keys())

                # 写入符号摘要
                if include_options.get('symbols', True):
                    f.write("\n## 🔍 符号摘要\n\n")
                    self._write_markdown_symbol_summary(f, analysis_results)

                # 写入导入关系
                if include_options.get('imports', True):
                    f.write("\n## 📦 导入关系\n\n")
                    self._write_markdown_import_summary(f, analysis_results)

                # 写入代码质量分析
                if include_options.get('quality_analysis', True):
                    self._write_markdown_quality_analysis(f, analysis_results)

                # 写入详细文件分析
                if include_options.get('source_code', True):
                    f.write("\n## 📄 详细文件分析\n\n")
                    self._write_markdown_detailed_analysis(f, analysis_results, include_options)

            self.logger.info(f"Markdown格式导出完成: {output_path}")
            return str(output_path)

        except Exception as e:
            self.logger.error(f"Markdown格式导出失败: {e}")
            raise

    @log_performance(LoggerMixin().logger)
    def export_to_repo_map(self, analysis_results: Dict[str, FileAnalysisResult], 
                          project_name: str, output_dir: str) -> str:
        """
        导出为仓库映射JSON格式
        
        Args:
            analysis_results: 分析结果字典
            project_name: 项目名称
            output_dir: 输出目录
            
        Returns:
            导出文件路径
        """
        timestamp = datetime.now().strftime(
            self.config_manager.get('export.timestamp_format', '%Y%m%d_%H%M%S') 
            if self.config_manager else '%Y%m%d_%H%M%S'
        )
        filename = f"{timestamp}_{project_name}_repo_map.json"
        output_path = Path(output_dir) / filename
        
        # 确保输出目录存在
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            repo_map = {
                'project_name': project_name,
                'analysis_time': datetime.now().isoformat(),
                'total_files': len(analysis_results),
                'total_lines': sum(result.line_count for result in analysis_results.values()),
                'languages': self._get_language_stats(analysis_results),
                'files': {}
            }
            
            for filepath, analysis in analysis_results.items():
                if analysis:
                    # 转换符号为字典格式
                    symbols_dict = [asdict(symbol) for symbol in analysis.symbols]
                    imports_dict = [asdict(import_info) for import_info in analysis.imports]
                    
                    file_data = {
                        'language': analysis.language,
                        'encoding': analysis.encoding,
                        'line_count': analysis.line_count,
                        'symbols': symbols_dict,
                        'imports': imports_dict,
                        'exports': analysis.exports,
                        'comments_count': len(analysis.comments),
                        'parse_time': analysis.parse_time,
                        'errors': analysis.errors
                    }

                    # 添加ANTLR深度分析结果
                    if analysis.semantic_info:
                        file_data['semantic_analysis'] = {
                            'complexity': analysis.semantic_info.complexity,
                            'depth': analysis.semantic_info.depth,
                            'patterns': analysis.semantic_info.patterns,
                            'metrics': analysis.semantic_info.metrics
                        }

                    if analysis.code_quality:
                        file_data['code_quality'] = {
                            'maintainability_index': analysis.code_quality.maintainability_index,
                            'cyclomatic_complexity': analysis.code_quality.cyclomatic_complexity,
                            'cognitive_complexity': analysis.code_quality.cognitive_complexity,
                            'code_smells': analysis.code_quality.code_smells,
                            'suggestions': analysis.code_quality.suggestions
                        }

                    repo_map['files'][filepath] = file_data
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(repo_map, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"仓库映射格式导出完成: {output_path}")
            return str(output_path)
            
        except Exception as e:
            self.logger.error(f"仓库映射格式导出失败: {e}")
            raise
    
    def export_to_yaml(self, analysis_results: Dict[str, FileAnalysisResult], 
                      project_name: str, output_dir: str) -> str:
        """
        导出为YAML格式
        
        Args:
            analysis_results: 分析结果字典
            project_name: 项目名称
            output_dir: 输出目录
            
        Returns:
            导出文件路径
        """
        timestamp = datetime.now().strftime(
            self.config_manager.get('export.timestamp_format', '%Y%m%d_%H%M%S') 
            if self.config_manager else '%Y%m%d_%H%M%S'
        )
        filename = f"{timestamp}_{project_name}_analysis.yaml"
        output_path = Path(output_dir) / filename
        
        # 确保输出目录存在
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            # 构建YAML数据结构
            yaml_data = {
                'project': {
                    'name': project_name,
                    'analysis_time': datetime.now().isoformat(),
                    'total_files': len(analysis_results),
                    'total_lines': sum(result.line_count for result in analysis_results.values()),
                    'languages': self._get_language_stats(analysis_results)
                },
                'files': {}
            }
            
            for filepath, analysis in analysis_results.items():
                if analysis:
                    yaml_data['files'][filepath] = {
                        'language': analysis.language,
                        'line_count': analysis.line_count,
                        'symbols': [asdict(symbol) for symbol in analysis.symbols],
                        'imports': [asdict(import_info) for import_info in analysis.imports],
                        'exports': analysis.exports
                    }
            
            with open(output_path, 'w', encoding='utf-8') as f:
                yaml.dump(yaml_data, f, default_flow_style=False, allow_unicode=True)
            
            self.logger.info(f"YAML格式导出完成: {output_path}")
            return str(output_path)
            
        except Exception as e:
            self.logger.error(f"YAML格式导出失败: {e}")
            raise

    def _write_project_header(self, file_handle, project_name: str,
                             analysis_results: Dict[str, FileAnalysisResult]):
        """写入项目头信息"""
        total_files = len(analysis_results)
        total_lines = sum(result.line_count for result in analysis_results.values())
        languages = self._get_language_stats(analysis_results)

        file_handle.write(f"# {project_name} - 代码分析结果\n\n")
        file_handle.write(f"**项目名称**: {project_name}\n")
        file_handle.write(f"**分析时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        file_handle.write(f"**文件总数**: {total_files}\n")
        file_handle.write(f"**代码行数**: {total_lines:,}\n")
        file_handle.write(f"**编程语言**: {', '.join(languages.keys())}\n\n")

        # 语言统计
        file_handle.write("### 语言统计\n\n")
        for lang, count in sorted(languages.items(), key=lambda x: x[1], reverse=True):
            percentage = (count / total_files) * 100
            file_handle.write(f"- **{lang}**: {count} 个文件 ({percentage:.1f}%)\n")
        file_handle.write("\n")

    def _write_file_tree(self, file_handle, filepaths: List[str]):
        """写入文件树结构"""
        # 构建树形结构
        tree = {}
        for filepath in sorted(filepaths):
            parts = Path(filepath).parts
            current = tree
            for part in parts:
                if part not in current:
                    current[part] = {}
                current = current[part]

        # 递归写入树形结构
        def write_tree(node, prefix="", is_last=True):
            items = list(node.items())
            for i, (name, children) in enumerate(items):
                is_last_item = i == len(items) - 1
                connector = "└── " if is_last_item else "├── "
                file_handle.write(f"{prefix}{connector}{name}\n")

                if children:
                    extension = "    " if is_last_item else "│   "
                    write_tree(children, prefix + extension, is_last_item)

        file_handle.write("```\n")
        write_tree(tree)
        file_handle.write("```\n")

    def _write_symbol_summary(self, file_handle, analysis_results: Dict[str, FileAnalysisResult]):
        """写入符号摘要"""
        symbol_stats = {}
        total_symbols = 0

        for filepath, analysis in analysis_results.items():
            if analysis and analysis.symbols:
                for symbol in analysis.symbols:
                    symbol_type = symbol.type
                    if symbol_type not in symbol_stats:
                        symbol_stats[symbol_type] = []
                    symbol_stats[symbol_type].append({
                        'name': symbol.name,
                        'file': filepath,
                        'line': symbol.line_start,
                        'parent': symbol.parent
                    })
                    total_symbols += 1

        file_handle.write(f"**符号总数**: {total_symbols}\n\n")

        for symbol_type, symbols in sorted(symbol_stats.items()):
            file_handle.write(f"### {symbol_type.title()} ({len(symbols)})\n\n")
            for symbol in sorted(symbols, key=lambda x: (x['file'], x['line'])):
                parent_info = f" (in {symbol['parent']})" if symbol['parent'] else ""
                file_handle.write(f"- **{symbol['name']}**{parent_info} - `{symbol['file']}:{symbol['line']}`\n")
            file_handle.write("\n")

    def _write_import_summary(self, file_handle, analysis_results: Dict[str, FileAnalysisResult]):
        """写入导入关系摘要"""
        import_stats = {}

        for filepath, analysis in analysis_results.items():
            if analysis and analysis.imports:
                for import_info in analysis.imports:
                    module = import_info.module
                    if module not in import_stats:
                        import_stats[module] = []
                    import_stats[module].append({
                        'file': filepath,
                        'line': import_info.line_number,
                        'items': import_info.items,
                        'alias': import_info.alias
                    })

        if import_stats:
            file_handle.write(f"**导入模块总数**: {len(import_stats)}\n\n")

            for module, imports in sorted(import_stats.items()):
                file_handle.write(f"### {module}\n\n")
                for import_info in sorted(imports, key=lambda x: x['file']):
                    items_info = f" ({', '.join(import_info['items'])})" if import_info['items'] else ""
                    alias_info = f" as {import_info['alias']}" if import_info['alias'] else ""
                    file_handle.write(f"- `{import_info['file']}:{import_info['line']}`{items_info}{alias_info}\n")
                file_handle.write("\n")
        else:
            file_handle.write("未发现导入语句。\n\n")

    def _write_file_content(self, file_handle, filepath: str, analysis: FileAnalysisResult,
                           include_options: Dict[str, bool]):
        """写入单个文件的内容和分析结果"""
        file_handle.write(f"### {filepath}\n\n")

        # 文件基本信息
        file_handle.write(f"**语言**: {analysis.language}  \n")
        file_handle.write(f"**编码**: {analysis.encoding}  \n")
        file_handle.write(f"**行数**: {analysis.line_count}  \n")
        if analysis.parse_time > 0:
            file_handle.write(f"**解析时间**: {analysis.parse_time:.3f}秒  \n")
        file_handle.write("\n")

        # 错误信息
        if analysis.errors:
            file_handle.write("**错误信息**:\n")
            for error in analysis.errors:
                file_handle.write(f"- {error}\n")
            file_handle.write("\n")

        # 符号摘要
        if include_options.get('symbols', True) and analysis.symbols:
            file_handle.write("**符号摘要**:\n")
            for symbol in analysis.symbols:
                modifiers = f" [{', '.join(symbol.modifiers)}]" if symbol.modifiers else ""
                params = f"({', '.join(symbol.parameters)})" if symbol.parameters else ""
                return_type = f" -> {symbol.return_type}" if symbol.return_type else ""
                parent = f" (in {symbol.parent})" if symbol.parent else ""

                file_handle.write(f"- **{symbol.type}** `{symbol.name}`{params}{return_type}{modifiers}{parent} - 第{symbol.line_start}行\n")
            file_handle.write("\n")

        # 导入信息
        if include_options.get('imports', True) and analysis.imports:
            file_handle.write("**导入模块**:\n")
            for import_info in analysis.imports:
                items = f" ({', '.join(import_info.items)})" if import_info.items else ""
                alias = f" as {import_info.alias}" if import_info.alias else ""
                file_handle.write(f"- `{import_info.module}`{items}{alias} - 第{import_info.line_number}行\n")
            file_handle.write("\n")

        # 导出信息
        if analysis.exports:
            file_handle.write("**导出符号**:\n")
            for export in analysis.exports:
                file_handle.write(f"- `{export}`\n")
            file_handle.write("\n")

        # 注释统计
        if include_options.get('comments', True) and analysis.comments:
            file_handle.write(f"**注释数量**: {len(analysis.comments)}\n\n")

        # ANTLR深度分析结果
        if analysis.semantic_info:
            file_handle.write("**语义分析**:\n")
            file_handle.write(f"- 代码复杂度: {analysis.semantic_info.complexity}\n")
            file_handle.write(f"- 嵌套深度: {analysis.semantic_info.depth}\n")
            if analysis.semantic_info.patterns:
                file_handle.write(f"- 设计模式: {', '.join(analysis.semantic_info.patterns)}\n")
            if analysis.semantic_info.metrics:
                metrics = analysis.semantic_info.metrics
                file_handle.write(f"- 代码行数: {metrics.get('code_lines', 0)}\n")
                file_handle.write(f"- 函数数量: {metrics.get('function_count', 0)}\n")
                file_handle.write(f"- 类数量: {metrics.get('class_count', 0)}\n")
            file_handle.write("\n")

        if analysis.code_quality:
            file_handle.write("**代码质量**:\n")
            file_handle.write(f"- 可维护性指数: {analysis.code_quality.maintainability_index:.1f}/100\n")
            file_handle.write(f"- 圈复杂度: {analysis.code_quality.cyclomatic_complexity}\n")
            file_handle.write(f"- 认知复杂度: {analysis.code_quality.cognitive_complexity}\n")
            if analysis.code_quality.code_smells:
                file_handle.write("- 代码异味:\n")
                for smell in analysis.code_quality.code_smells:
                    file_handle.write(f"  - {smell}\n")
            if analysis.code_quality.suggestions:
                file_handle.write("- 改进建议:\n")
                for suggestion in analysis.code_quality.suggestions:
                    file_handle.write(f"  - {suggestion}\n")
            file_handle.write("\n")

        # 源代码
        if include_options.get('source_code', True):
            try:
                with open(filepath, 'r', encoding=analysis.encoding, errors='ignore') as source_file:
                    content = source_file.read()

                    # 限制显示的行数
                    max_lines = self.config_manager.get('export.max_file_preview_lines', 1000) if self.config_manager else 1000
                    lines = content.splitlines()

                    if len(lines) > max_lines:
                        file_handle.write(f"**源代码** (显示前{max_lines}行，共{len(lines)}行):\n\n")
                        content = '\n'.join(lines[:max_lines])
                        content += f"\n\n... (省略剩余{len(lines) - max_lines}行)"
                    else:
                        file_handle.write("**源代码**:\n\n")

                    ext = Path(filepath).suffix[1:] or 'text'
                    file_handle.write(f"```{ext}\n")
                    file_handle.write(content)
                    file_handle.write("\n```\n\n")

            except Exception as e:
                file_handle.write(f"无法读取文件内容: {e}\n\n")

        file_handle.write("---\n\n")

    def _get_language_stats(self, analysis_results: Dict[str, FileAnalysisResult]) -> Dict[str, int]:
        """获取语言统计信息"""
        stats = {}
        for analysis in analysis_results.values():
            if analysis:
                lang = analysis.language
                stats[lang] = stats.get(lang, 0) + 1
        return stats

    def export_custom_template(self, analysis_results: Dict[str, FileAnalysisResult],
                              project_name: str, output_dir: str,
                              template_name: str, context: Dict[str, Any] = None) -> str:
        """
        使用自定义模板导出

        Args:
            analysis_results: 分析结果字典
            project_name: 项目名称
            output_dir: 输出目录
            template_name: 模板名称
            context: 额外的模板上下文

        Returns:
            导出文件路径
        """
        if template_name not in self.templates:
            raise ValueError(f"模板不存在: {template_name}")

        template = self.templates[template_name]

        # 构建模板上下文
        template_context = {
            'project_name': project_name,
            'analysis_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'total_files': len(analysis_results),
            'total_lines': sum(result.line_count for result in analysis_results.values()),
            'languages': self._get_language_stats(analysis_results)
        }

        if context:
            template_context.update(context)

        # 渲染模板
        try:
            rendered_content = template.render(template_context)

            # 保存到文件
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{timestamp}_{project_name}_{template_name}.txt"
            output_path = Path(output_dir) / filename

            output_path.parent.mkdir(parents=True, exist_ok=True)

            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(rendered_content)

            self.logger.info(f"自定义模板导出完成: {output_path}")
            return str(output_path)

        except Exception as e:
            self.logger.error(f"自定义模板导出失败: {e}")
            raise

    def add_template(self, name: str, template_content: str, description: str = ""):
        """添加自定义模板"""
        self.templates[name] = ExportTemplate(name, template_content, description)
        self.logger.info(f"已添加模板: {name}")

    def get_available_templates(self) -> List[str]:
        """获取可用的模板列表"""
        return list(self.templates.keys())

    def get_template_description(self, template_name: str) -> str:
        """获取模板描述"""
        if template_name in self.templates:
            return self.templates[template_name].description
        return ""

    # Markdown格式辅助方法
    def _write_markdown_header(self, file_handle, project_name: str, analysis_results: Dict[str, FileAnalysisResult]):
        """写入Markdown头信息"""
        file_handle.write(f"# 📊 {project_name} - 代码分析报告\n\n")
        file_handle.write(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        file_handle.write(f"**分析文件数**: {len(analysis_results)}\n\n")

        # 语言统计
        language_stats = {}
        for analysis in analysis_results.values():
            lang = analysis.language
            language_stats[lang] = language_stats.get(lang, 0) + 1

        file_handle.write("**语言分布**:\n")
        for lang, count in sorted(language_stats.items(), key=lambda x: x[1], reverse=True):
            file_handle.write(f"- {lang}: {count} 个文件\n")
        file_handle.write("\n")

        file_handle.write("---\n\n")

    def _write_markdown_statistics(self, file_handle, analysis_results: Dict[str, FileAnalysisResult]):
        """写入Markdown统计信息"""
        file_handle.write("## 📈 项目统计\n\n")

        total_lines = sum(analysis.line_count for analysis in analysis_results.values())
        total_symbols = sum(len(analysis.symbols) for analysis in analysis_results.values())
        total_imports = sum(len(analysis.imports) for analysis in analysis_results.values())
        total_comments = sum(len(analysis.comments) for analysis in analysis_results.values())

        # 基础统计表格
        file_handle.write("| 指标 | 数量 |\n")
        file_handle.write("|------|------|\n")
        file_handle.write(f"| 📁 总文件数 | {len(analysis_results)} |\n")
        file_handle.write(f"| 📝 总代码行数 | {total_lines:,} |\n")
        file_handle.write(f"| 🔍 总符号数 | {total_symbols:,} |\n")
        file_handle.write(f"| 📦 总导入数 | {total_imports:,} |\n")
        file_handle.write(f"| 💬 总注释数 | {total_comments:,} |\n")
        file_handle.write("\n")

        # ANTLR质量统计
        quality_files = [a for a in analysis_results.values() if a.code_quality]
        if quality_files:
            avg_maintainability = sum(a.code_quality.maintainability_index for a in quality_files) / len(quality_files)
            avg_complexity = sum(a.code_quality.cyclomatic_complexity for a in quality_files) / len(quality_files)

            file_handle.write("### 🎯 代码质量概览\n\n")
            file_handle.write("| 质量指标 | 平均值 |\n")
            file_handle.write("|----------|--------|\n")
            file_handle.write(f"| 🔧 可维护性指数 | {avg_maintainability:.1f}/100 |\n")
            file_handle.write(f"| 🔄 平均圈复杂度 | {avg_complexity:.1f} |\n")
            file_handle.write(f"| 📊 质量分析文件数 | {len(quality_files)} |\n")
            file_handle.write("\n")

    def _write_markdown_file_tree(self, file_handle, filepaths):
        """写入Markdown文件树"""
        # 构建文件树结构
        tree_structure = {}
        for filepath in sorted(filepaths):
            parts = Path(filepath).parts
            current = tree_structure
            for part in parts:
                if part not in current:
                    current[part] = {}
                current = current[part]

        def write_tree_level(structure, level=0):
            for name, children in sorted(structure.items()):
                indent = "  " * level
                if children:  # 目录
                    file_handle.write(f"{indent}- 📁 **{name}**\n")
                    write_tree_level(children, level + 1)
                else:  # 文件
                    file_handle.write(f"{indent}- 📄 {name}\n")

        write_tree_level(tree_structure)
        file_handle.write("\n")

    def _write_markdown_symbol_summary(self, file_handle, analysis_results: Dict[str, FileAnalysisResult]):
        """写入Markdown符号摘要"""
        symbol_stats = {}
        for analysis in analysis_results.values():
            for symbol in analysis.symbols:
                symbol_type = symbol.type
                if symbol_type not in symbol_stats:
                    symbol_stats[symbol_type] = []
                symbol_stats[symbol_type].append({
                    'name': symbol.name,
                    'file': Path(analysis.filepath).name,
                    'line': symbol.line_start,
                    'parent': symbol.parent
                })

        if not symbol_stats:
            file_handle.write("*未发现符号*\n\n")
            return

        # 符号统计表格
        file_handle.write("| 符号类型 | 数量 |\n")
        file_handle.write("|----------|------|\n")
        for symbol_type, symbols in sorted(symbol_stats.items()):
            emoji = self._get_symbol_emoji(symbol_type)
            file_handle.write(f"| {emoji} {symbol_type.title()} | {len(symbols)} |\n")
        file_handle.write("\n")

        # 详细符号列表（只显示前10个最常见的类型）
        sorted_types = sorted(symbol_stats.items(), key=lambda x: len(x[1]), reverse=True)[:10]
        for symbol_type, symbols in sorted_types:
            if len(symbols) > 0:
                emoji = self._get_symbol_emoji(symbol_type)
                file_handle.write(f"### {emoji} {symbol_type.title()} ({len(symbols)})\n\n")

                # 只显示前20个符号，避免文档过长
                display_symbols = symbols[:20]
                for symbol in sorted(display_symbols, key=lambda x: (x['file'], x['line'])):
                    parent_info = f" *(in {symbol['parent']})*" if symbol['parent'] else ""
                    file_handle.write(f"- **{symbol['name']}**{parent_info} - `{symbol['file']}:{symbol['line']}`\n")

                if len(symbols) > 20:
                    file_handle.write(f"- *... 还有 {len(symbols) - 20} 个 {symbol_type}*\n")
                file_handle.write("\n")

    def _get_symbol_emoji(self, symbol_type: str) -> str:
        """获取符号类型对应的emoji"""
        emoji_map = {
            'function': '🔧',
            'method': '⚙️',
            'class': '🏗️',
            'interface': '🔌',
            'enum': '📋',
            'variable': '📦',
            'constant': '🔒',
            'property': '🏷️',
            'module': '📁',
            'namespace': '🗂️',
            'struct': '🧱',
            'trait': '🎭',
            'type': '🏷️'
        }
        return emoji_map.get(symbol_type, '🔍')

    def _write_markdown_import_summary(self, file_handle, analysis_results: Dict[str, FileAnalysisResult]):
        """写入Markdown导入关系摘要"""
        import_stats = {}
        for analysis in analysis_results.values():
            for import_info in analysis.imports:
                module = import_info.module
                if module not in import_stats:
                    import_stats[module] = []
                import_stats[module].append({
                    'file': Path(analysis.filepath).name,
                    'line': import_info.line_number,
                    'items': import_info.items
                })

        if not import_stats:
            file_handle.write("*未发现导入语句*\n\n")
            return

        # 最常用的导入模块
        sorted_imports = sorted(import_stats.items(), key=lambda x: len(x[1]), reverse=True)[:15]

        file_handle.write("### 📦 最常用的导入模块\n\n")
        file_handle.write("| 模块名 | 使用次数 | 使用文件 |\n")
        file_handle.write("|--------|----------|----------|\n")

        for module, usages in sorted_imports:
            files = [usage['file'] for usage in usages]
            unique_files = list(set(files))
            file_list = ', '.join(unique_files[:3])
            if len(unique_files) > 3:
                file_list += f", ... (+{len(unique_files) - 3})"

            file_handle.write(f"| `{module}` | {len(usages)} | {file_list} |\n")

        file_handle.write("\n")

    def _write_markdown_quality_analysis(self, file_handle, analysis_results: Dict[str, FileAnalysisResult]):
        """写入Markdown代码质量分析"""
        quality_files = [a for a in analysis_results.values() if a.code_quality]

        if not quality_files:
            return

        file_handle.write("## 🎯 代码质量分析\n\n")

        # 质量分布
        maintainability_ranges = {'优秀 (80-100)': 0, '良好 (60-79)': 0, '一般 (40-59)': 0, '较差 (0-39)': 0}
        complexity_ranges = {'简单 (1-5)': 0, '中等 (6-10)': 0, '复杂 (11-20)': 0, '非常复杂 (>20)': 0}

        for analysis in quality_files:
            mi = analysis.code_quality.maintainability_index
            cc = analysis.code_quality.cyclomatic_complexity

            if mi >= 80:
                maintainability_ranges['优秀 (80-100)'] += 1
            elif mi >= 60:
                maintainability_ranges['良好 (60-79)'] += 1
            elif mi >= 40:
                maintainability_ranges['一般 (40-59)'] += 1
            else:
                maintainability_ranges['较差 (0-39)'] += 1

            if cc <= 5:
                complexity_ranges['简单 (1-5)'] += 1
            elif cc <= 10:
                complexity_ranges['中等 (6-10)'] += 1
            elif cc <= 20:
                complexity_ranges['复杂 (11-20)'] += 1
            else:
                complexity_ranges['非常复杂 (>20)'] += 1

        file_handle.write("### 🔧 可维护性分布\n\n")
        file_handle.write("| 等级 | 文件数 | 百分比 |\n")
        file_handle.write("|------|--------|--------|\n")
        for level, count in maintainability_ranges.items():
            percentage = (count / len(quality_files)) * 100 if quality_files else 0
            file_handle.write(f"| {level} | {count} | {percentage:.1f}% |\n")
        file_handle.write("\n")

        file_handle.write("### 🔄 复杂度分布\n\n")
        file_handle.write("| 等级 | 文件数 | 百分比 |\n")
        file_handle.write("|------|--------|--------|\n")
        for level, count in complexity_ranges.items():
            percentage = (count / len(quality_files)) * 100 if quality_files else 0
            file_handle.write(f"| {level} | {count} | {percentage:.1f}% |\n")
        file_handle.write("\n")

        # 需要关注的文件
        problematic_files = []
        for analysis in quality_files:
            issues = []
            if analysis.code_quality.maintainability_index < 60:
                issues.append(f"可维护性较低 ({analysis.code_quality.maintainability_index:.1f})")
            if analysis.code_quality.cyclomatic_complexity > 10:
                issues.append(f"复杂度较高 ({analysis.code_quality.cyclomatic_complexity})")
            if analysis.code_quality.code_smells:
                issues.extend(analysis.code_quality.code_smells[:2])  # 只显示前2个问题

            if issues:
                problematic_files.append({
                    'file': Path(analysis.filepath).name,
                    'issues': issues
                })

        if problematic_files:
            file_handle.write("### ⚠️ 需要关注的文件\n\n")
            for file_info in problematic_files[:10]:  # 只显示前10个
                file_handle.write(f"**📄 {file_info['file']}**:\n")
                for issue in file_info['issues']:
                    file_handle.write(f"- {issue}\n")
                file_handle.write("\n")

    def _write_markdown_detailed_analysis(self, file_handle, analysis_results: Dict[str, FileAnalysisResult],
                                         include_options: Dict[str, bool]):
        """写入Markdown详细文件分析"""
        # 按语言分组
        language_groups = {}
        for filepath, analysis in analysis_results.items():
            lang = analysis.language
            if lang not in language_groups:
                language_groups[lang] = []
            language_groups[lang].append((filepath, analysis))

        for language, files in sorted(language_groups.items()):
            if not files:
                continue

            file_handle.write(f"### 📝 {language.title()} 文件\n\n")

            for filepath, analysis in sorted(files, key=lambda x: x[0]):
                file_name = Path(filepath).name
                file_handle.write(f"#### 📄 {file_name}\n\n")

                # 基本信息
                file_handle.write("**基本信息**:\n")
                file_handle.write(f"- 📍 路径: `{filepath}`\n")
                file_handle.write(f"- 📝 行数: {analysis.line_count}\n")
                file_handle.write(f"- 🔤 编码: {analysis.encoding}\n")
                file_handle.write(f"- 🔍 符号数: {len(analysis.symbols)}\n")
                file_handle.write(f"- 📦 导入数: {len(analysis.imports)}\n")
                file_handle.write(f"- 💬 注释数: {len(analysis.comments)}\n")
                file_handle.write("\n")

                # ANTLR分析结果
                if analysis.semantic_info:
                    file_handle.write("**语义分析**:\n")
                    file_handle.write(f"- 🔄 代码复杂度: {analysis.semantic_info.complexity}\n")
                    file_handle.write(f"- 📊 嵌套深度: {analysis.semantic_info.depth}\n")
                    if analysis.semantic_info.patterns:
                        file_handle.write(f"- 🎨 设计模式: {', '.join(analysis.semantic_info.patterns)}\n")
                    if analysis.semantic_info.metrics:
                        metrics = analysis.semantic_info.metrics
                        file_handle.write(f"- 📈 代码行数: {metrics.get('code_lines', 0)}\n")
                        file_handle.write(f"- 🔧 函数数量: {metrics.get('function_count', 0)}\n")
                        file_handle.write(f"- 🏗️ 类数量: {metrics.get('class_count', 0)}\n")
                    file_handle.write("\n")

                if analysis.code_quality:
                    file_handle.write("**代码质量**:\n")
                    file_handle.write(f"- 🎯 可维护性指数: {analysis.code_quality.maintainability_index:.1f}/100\n")
                    file_handle.write(f"- 🔄 圈复杂度: {analysis.code_quality.cyclomatic_complexity}\n")
                    file_handle.write(f"- 🧠 认知复杂度: {analysis.code_quality.cognitive_complexity}\n")

                    if analysis.code_quality.code_smells:
                        file_handle.write("- ⚠️ 代码异味:\n")
                        for smell in analysis.code_quality.code_smells:
                            file_handle.write(f"  - {smell}\n")

                    if analysis.code_quality.suggestions:
                        file_handle.write("- 💡 改进建议:\n")
                        for suggestion in analysis.code_quality.suggestions:
                            file_handle.write(f"  - {suggestion}\n")
                    file_handle.write("\n")

                # 符号列表
                if analysis.symbols and include_options.get('symbols', True):
                    file_handle.write("**符号列表**:\n")
                    symbol_groups = {}
                    for symbol in analysis.symbols:
                        if symbol.type not in symbol_groups:
                            symbol_groups[symbol.type] = []
                        symbol_groups[symbol.type].append(symbol)

                    for symbol_type, symbols in sorted(symbol_groups.items()):
                        emoji = self._get_symbol_emoji(symbol_type)
                        file_handle.write(f"- {emoji} **{symbol_type.title()}**: ")
                        symbol_names = [s.name for s in sorted(symbols, key=lambda x: x.line_start)]
                        file_handle.write(", ".join(f"`{name}`" for name in symbol_names[:10]))
                        if len(symbols) > 10:
                            file_handle.write(f", ... (+{len(symbols) - 10})")
                        file_handle.write("\n")
                    file_handle.write("\n")

                # 导入列表
                if analysis.imports and include_options.get('imports', True):
                    file_handle.write("**导入模块**:\n")
                    for import_info in analysis.imports:
                        if import_info.items:
                            items_str = f" ({', '.join(import_info.items[:5])})"
                            if len(import_info.items) > 5:
                                items_str += f" +{len(import_info.items) - 5}"
                        else:
                            items_str = ""
                        file_handle.write(f"- `{import_info.module}`{items_str}\n")
                    file_handle.write("\n")

                # 源代码（可选，截断显示）
                if include_options.get('source_code', False):
                    try:
                        with open(filepath, 'r', encoding=analysis.encoding) as f:
                            content = f.read()

                        lines = content.splitlines()
                        if len(lines) > 50:  # 只显示前50行
                            content_preview = '\n'.join(lines[:50])
                            file_handle.write("**源代码预览** (前50行):\n\n")
                            file_handle.write(f"```{language}\n{content_preview}\n```\n")
                            file_handle.write(f"*... 还有 {len(lines) - 50} 行*\n\n")
                        else:
                            file_handle.write("**源代码**:\n\n")
                            file_handle.write(f"```{language}\n{content}\n```\n\n")
                    except Exception as e:
                        file_handle.write(f"*无法读取源代码: {e}*\n\n")

                file_handle.write("---\n\n")
