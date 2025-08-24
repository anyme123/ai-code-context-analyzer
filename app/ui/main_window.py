#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
主窗口界面模块

AI代码上下文分析工具的主要用户界面
"""

import os
import sys
from pathlib import Path
from typing import Optional, Dict, Any

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QMenuBar, QStatusBar, QToolBar, QFileDialog, QMessageBox,
    QProgressBar, QLabel, QPushButton, QTextEdit, QTreeWidget,
    QTreeWidgetItem, QTabWidget, QGroupBox, QCheckBox, QComboBox,
    QSpinBox, QLineEdit, QApplication, QDialog
)
from PySide6.QtCore import Qt, QThread, Signal, QTimer, QSettings
from PySide6.QtGui import QAction, QIcon, QFont, QTextCursor

from app.core.config import ConfigManager
from app.core.analyzer import CodeAnalyzer
from app.core.exporter import CodeExporter
from app.core.file_manager import FileManager
from app.core.file_selection import FileSelectionManager
from app.ui.file_tree_widget import SelectableFileTreeWidget
from app.ui.filter_config_dialog import FilterConfigDialog
from app.utils.logger import LoggerMixin


class AnalysisWorker(QThread):
    """代码分析工作线程"""
    
    progress_updated = Signal(int, str)  # 进度百分比, 状态消息
    analysis_completed = Signal(dict)  # 分析结果
    error_occurred = Signal(str)  # 错误消息
    
    def __init__(self, project_path: str, analyzer: CodeAnalyzer, enable_antlr: bool = True, selected_files: list = None):
        super().__init__()
        self.project_path = project_path
        self.analyzer = analyzer
        self.enable_antlr = enable_antlr
        self.selected_files = selected_files or []
        self.is_cancelled = False
    
    def run(self):
        """执行分析任务"""
        try:
            self.progress_updated.emit(0, "开始分析项目...")

            # 如果有选中的文件列表，只分析这些文件
            if self.selected_files:
                results = self.analyze_selected_files()
            else:
                # 否则分析整个项目
                results = self.analyzer.analyze_project(self.project_path)

            if self.is_cancelled:
                return

            self.progress_updated.emit(100, "分析完成")
            self.analysis_completed.emit(results)

        except Exception as e:
            self.error_occurred.emit(str(e))

    def analyze_selected_files(self):
        """分析选中的文件"""
        results = {}
        total_files = len(self.selected_files)

        for i, file_path in enumerate(self.selected_files):
            if self.is_cancelled:
                break

            # 更新进度
            progress = int((i / total_files) * 100)
            self.progress_updated.emit(progress, f"分析文件: {Path(file_path).name}")

            # 分析单个文件
            result = self.analyzer.analyze_file(file_path)
            if result:
                results[file_path] = result

        return results
    
    def cancel(self):
        """取消分析"""
        self.is_cancelled = True


class MainWindow(QMainWindow, LoggerMixin):
    """主窗口类"""
    
    def __init__(self, config_manager: ConfigManager):
        super().__init__()
        self.config_manager = config_manager
        self.analyzer = CodeAnalyzer(enable_antlr=True)
        self.exporter = CodeExporter(config_manager)
        self.file_manager = FileManager(config_manager)
        self.selection_manager = FileSelectionManager(config_manager)

        self.current_project_path = None
        self.analysis_results = {}
        self.analysis_worker = None
        
        self.init_ui()
        self.load_settings()
        self.setup_connections()
    
    def init_ui(self):
        """初始化用户界面"""
        self.setWindowTitle("AI代码上下文分析工具")
        self.setMinimumSize(1000, 700)
        
        # 设置中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建主布局
        main_layout = QHBoxLayout(central_widget)
        
        # 创建分割器
        splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(splitter)
        
        # 左侧面板 - 项目和文件树
        left_panel = self.create_left_panel()
        splitter.addWidget(left_panel)
        
        # 右侧面板 - 分析结果和导出
        right_panel = self.create_right_panel()
        splitter.addWidget(right_panel)
        
        # 设置分割器比例
        splitter.setSizes([300, 700])
        
        # 创建菜单栏
        self.create_menu_bar()
        
        # 创建工具栏
        self.create_toolbar()
        
        # 创建状态栏
        self.create_status_bar()
    
    def create_left_panel(self) -> QWidget:
        """创建左侧面板"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # 项目选择区域
        project_group = QGroupBox("项目")
        project_layout = QVBoxLayout(project_group)
        
        # 项目路径显示
        self.project_path_label = QLabel("未选择项目")
        self.project_path_label.setWordWrap(True)
        project_layout.addWidget(self.project_path_label)
        
        # 选择项目按钮
        self.select_project_btn = QPushButton("选择项目文件夹")
        self.select_project_btn.clicked.connect(self.select_project)
        project_layout.addWidget(self.select_project_btn)
        
        # 分析按钮
        self.analyze_btn = QPushButton("开始分析")
        self.analyze_btn.clicked.connect(self.start_analysis)
        self.analyze_btn.setEnabled(False)
        project_layout.addWidget(self.analyze_btn)
        
        layout.addWidget(project_group)
        
        # 文件树
        files_group = QGroupBox("项目文件")
        files_layout = QVBoxLayout(files_group)

        # 批量操作按钮
        buttons_layout = QHBoxLayout()

        # 选择操作按钮
        self.select_all_btn = QPushButton("智能全选")
        self.select_all_btn.clicked.connect(self.smart_select_files)
        self.select_all_btn.setToolTip("智能选择代码文件，自动排除构建文件、依赖文件等")
        buttons_layout.addWidget(self.select_all_btn)

        self.select_all_raw_btn = QPushButton("全选")
        self.select_all_raw_btn.clicked.connect(self.select_all_files)
        self.select_all_raw_btn.setToolTip("选择所有文件（包括非代码文件）")
        buttons_layout.addWidget(self.select_all_raw_btn)

        self.deselect_all_btn = QPushButton("全不选")
        self.deselect_all_btn.clicked.connect(self.deselect_all_files)
        buttons_layout.addWidget(self.deselect_all_btn)

        self.invert_selection_btn = QPushButton("反选")
        self.invert_selection_btn.clicked.connect(self.invert_file_selection)
        buttons_layout.addWidget(self.invert_selection_btn)

        # 添加分隔符
        buttons_layout.addWidget(QLabel("|"))

        # 展开/折叠操作按钮
        self.expand_all_btn = QPushButton("全部展开")
        self.expand_all_btn.clicked.connect(self.expand_all_items)
        self.expand_all_btn.setToolTip("展开文件树中的所有目录")
        buttons_layout.addWidget(self.expand_all_btn)

        self.collapse_all_btn = QPushButton("全部折叠")
        self.collapse_all_btn.clicked.connect(self.collapse_all_items)
        self.collapse_all_btn.setToolTip("折叠文件树中的所有目录")
        buttons_layout.addWidget(self.collapse_all_btn)

        files_layout.addLayout(buttons_layout)

        # 创建可选择的文件树
        self.file_tree = SelectableFileTreeWidget()
        self.file_tree.set_selection_manager(self.selection_manager)
        files_layout.addWidget(self.file_tree)

        layout.addWidget(files_group)
        
        return panel
    
    def create_right_panel(self) -> QWidget:
        """创建右侧面板"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # 创建标签页
        self.tab_widget = QTabWidget()
        layout.addWidget(self.tab_widget)
        
        # 分析结果标签页
        self.results_tab = self.create_results_tab()
        self.tab_widget.addTab(self.results_tab, "分析结果")
        
        # 导出设置标签页
        self.export_tab = self.create_export_tab()
        self.tab_widget.addTab(self.export_tab, "导出设置")
        
        return panel
    
    def create_results_tab(self) -> QWidget:
        """创建分析结果标签页"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 结果显示区域
        self.results_text = QTextEdit()
        self.results_text.setReadOnly(True)
        self.results_text.setFont(QFont("Consolas", 10))
        layout.addWidget(self.results_text)
        
        return tab
    
    def create_export_tab(self) -> QWidget:
        """创建导出设置标签页"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 导出格式选择
        format_group = QGroupBox("导出格式")
        format_layout = QVBoxLayout(format_group)
        
        self.export_format = QComboBox()
        self.export_format.addItems(["llmtxt", "markdown", "repo_map", "yaml"])
        self.export_format.setToolTip("选择导出格式：\n- llmtxt: AI训练友好的文本格式\n- markdown: 美观的文档格式，包含统计和质量分析\n- repo_map: 结构化JSON格式\n- yaml: 人类可读的YAML格式")
        format_layout.addWidget(self.export_format)
        
        layout.addWidget(format_group)
        
        # 导出选项
        options_group = QGroupBox("导出选项")
        options_layout = QVBoxLayout(options_group)
        
        self.include_file_tree = QCheckBox("包含文件树")
        self.include_file_tree.setChecked(True)
        options_layout.addWidget(self.include_file_tree)
        
        self.include_symbols = QCheckBox("包含符号信息")
        self.include_symbols.setChecked(True)
        options_layout.addWidget(self.include_symbols)
        
        self.include_imports = QCheckBox("包含导入信息")
        self.include_imports.setChecked(True)
        options_layout.addWidget(self.include_imports)
        
        self.include_source_code = QCheckBox("包含源代码")
        self.include_source_code.setChecked(True)
        options_layout.addWidget(self.include_source_code)

        self.enable_antlr = QCheckBox("启用ANTLR深度分析")
        self.enable_antlr.setChecked(True)
        self.enable_antlr.setToolTip("启用ANTLR进行代码质量分析和语义分析")
        options_layout.addWidget(self.enable_antlr)

        layout.addWidget(options_group)
        
        # 导出按钮
        self.export_btn = QPushButton("导出分析结果")
        self.export_btn.clicked.connect(self.export_results)
        self.export_btn.setEnabled(False)
        layout.addWidget(self.export_btn)
        
        # 添加弹性空间
        layout.addStretch()
        
        return tab
    
    def create_menu_bar(self):
        """创建菜单栏"""
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu("文件")
        
        open_action = QAction("打开项目", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self.select_project)
        file_menu.addAction(open_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("退出", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 工具菜单
        tools_menu = menubar.addMenu("工具")

        analyze_action = QAction("开始分析", self)
        analyze_action.setShortcut("F5")
        analyze_action.triggered.connect(self.start_analysis)
        tools_menu.addAction(analyze_action)

        export_action = QAction("导出结果", self)
        export_action.setShortcut("Ctrl+E")
        export_action.triggered.connect(self.export_results)
        tools_menu.addAction(export_action)

        tools_menu.addSeparator()

        # 文件树展开/折叠选项
        expand_all_action = QAction("展开所有目录", self)
        expand_all_action.setShortcut("Ctrl+Shift+E")
        expand_all_action.triggered.connect(self.expand_all_items)
        tools_menu.addAction(expand_all_action)

        collapse_all_action = QAction("折叠所有目录", self)
        collapse_all_action.setShortcut("Ctrl+Shift+C")
        collapse_all_action.triggered.connect(self.collapse_all_items)
        tools_menu.addAction(collapse_all_action)

        smart_expand_action = QAction("智能展开", self)
        smart_expand_action.setShortcut("Ctrl+Alt+E")
        smart_expand_action.setToolTip("只展开包含选中文件的目录")
        smart_expand_action.triggered.connect(self.smart_expand_items)
        tools_menu.addAction(smart_expand_action)

        tools_menu.addSeparator()

        filter_config_action = QAction("智能过滤配置...", self)
        filter_config_action.triggered.connect(self.show_filter_config)
        tools_menu.addAction(filter_config_action)

        tools_menu.addSeparator()

        # 移除主题切换菜单（只保留浅色主题）
        
        # 帮助菜单
        help_menu = menubar.addMenu("帮助")
        
        about_action = QAction("关于", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def create_toolbar(self):
        """创建工具栏"""
        toolbar = self.addToolBar("主工具栏")
        
        # 打开项目
        open_action = QAction("打开项目", self)
        open_action.triggered.connect(self.select_project)
        toolbar.addAction(open_action)
        
        toolbar.addSeparator()
        
        # 开始分析
        analyze_action = QAction("开始分析", self)
        analyze_action.triggered.connect(self.start_analysis)
        toolbar.addAction(analyze_action)
        
        # 导出结果
        export_action = QAction("导出结果", self)
        export_action.triggered.connect(self.export_results)
        toolbar.addAction(export_action)
    
    def create_status_bar(self):
        """创建状态栏"""
        self.status_bar = self.statusBar()
        
        # 状态标签
        self.status_label = QLabel("就绪")
        self.status_bar.addWidget(self.status_label)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.status_bar.addPermanentWidget(self.progress_bar)

    def setup_connections(self):
        """设置信号连接"""
        # 文件树双击事件
        self.file_tree.item_double_clicked.connect(self.show_file_preview)

        # 文件选择状态改变事件
        self.file_tree.selection_changed.connect(self.on_file_selection_changed)

    def select_project(self):
        """选择项目文件夹"""
        dialog = QFileDialog()
        project_path = dialog.getExistingDirectory(
            self,
            "选择项目文件夹",
            self.config_manager.get('ui.dialogs.last_directory', str(Path.home()))
        )

        if project_path:
            try:
                # 设置项目
                project_info = self.file_manager.set_project(project_path)
                self.current_project_path = project_path

                # 更新界面
                self.project_path_label.setText(f"项目: {project_info.name}\n路径: {project_path}")
                self.analyze_btn.setEnabled(True)

                # 更新文件树
                self.update_file_tree()

                # 加载保存的选择状态
                self.selection_manager.load_selection_state(project_path)

                # 保存最后使用的目录
                self.config_manager.set('ui.dialogs.last_directory', str(Path(project_path).parent))
                self.config_manager.add_recent_project(project_path)

                # 更新状态显示
                summary = self.selection_manager.get_selection_summary()
                self.status_label.setText(f"已加载项目: {project_info.name} ({project_info.total_files} 个文件) - {summary}")

            except Exception as e:
                QMessageBox.critical(self, "错误", f"加载项目失败:\n{str(e)}")
                self.logger.error(f"加载项目失败: {e}")

    def update_file_tree(self):
        """更新文件树"""
        if not self.current_project_path:
            return

        try:
            # 清空文件树
            self.file_tree.clear_tree()

            # 设置项目路径到选择管理器
            self.selection_manager.set_project(self.current_project_path)

            # 填充文件树
            self.populate_file_tree(Path(self.current_project_path))

            # 更新选择状态
            self.file_tree.update_selection_states()

        except Exception as e:
            self.logger.error(f"更新文件树失败: {e}")

    def populate_file_tree(self, project_path: Path, max_depth: int = 3):
        """填充文件树"""
        # 添加根项目
        root_item = self.file_tree.add_file_item(
            str(project_path),
            is_directory=True,
            file_size=0
        )

        # 递归添加子项
        self._populate_tree_recursive(root_item, project_path, max_depth, 0)

        # 展开根节点
        root_item.setExpanded(True)

    def _populate_tree_recursive(self, parent_item, directory: Path, max_depth: int, current_depth: int):
        """递归填充文件树"""
        if current_depth >= max_depth:
            return

        try:
            # 获取目录内容
            items = []
            for item in directory.iterdir():
                if not item.name.startswith('.'):  # 跳过隐藏文件
                    items.append(item)

            # 排序：目录在前，文件在后
            items.sort(key=lambda x: (x.is_file(), x.name.lower()))

            for item in items[:50]:  # 限制显示数量
                file_size = 0
                if item.is_file():
                    try:
                        file_size = item.stat().st_size
                    except (OSError, PermissionError):
                        file_size = 0

                # 添加到文件树
                tree_item = self.file_tree.add_file_item(
                    str(item),
                    is_directory=item.is_dir(),
                    file_size=file_size,
                    parent_item=parent_item
                )

                if item.is_dir():
                    # 递归添加子目录
                    self._populate_tree_recursive(tree_item, item, max_depth, current_depth + 1)

        except (OSError, PermissionError) as e:
            self.logger.warning(f"无法访问目录 {directory}: {e}")

    def _add_tree_items(self, parent_item: QTreeWidgetItem, directory: Path, max_depth: int = 3, current_depth: int = 0):
        """递归添加树项目"""
        if current_depth >= max_depth:
            return

        try:
            # 获取目录内容
            items = []
            for item in directory.iterdir():
                if not item.name.startswith('.'):  # 跳过隐藏文件
                    items.append(item)

            # 排序：目录在前，文件在后
            items.sort(key=lambda x: (x.is_file(), x.name.lower()))

            for item in items[:50]:  # 限制显示数量
                tree_item = QTreeWidgetItem(parent_item)
                tree_item.setText(0, item.name)
                tree_item.setData(0, Qt.UserRole, str(item))

                if item.is_dir():
                    # 目录图标和递归添加子项
                    tree_item.setText(0, f"📁 {item.name}")
                    self._add_tree_items(tree_item, item, max_depth, current_depth + 1)
                else:
                    # 文件图标
                    tree_item.setText(0, f"📄 {item.name}")

        except (OSError, PermissionError) as e:
            self.logger.warning(f"无法访问目录 {directory}: {e}")

    def on_file_tree_double_click(self, item: QTreeWidgetItem, column: int):
        """文件树双击事件处理"""
        file_path = item.data(0, Qt.UserRole)
        if file_path and Path(file_path).is_file():
            # 在结果区域显示文件内容预览
            self.show_file_preview(file_path)

    def show_file_preview(self, file_path: str):
        """显示文件预览"""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read(5000)  # 只读取前5000个字符

            self.results_text.clear()
            self.results_text.append(f"文件预览: {file_path}\n")
            self.results_text.append("=" * 50)
            self.results_text.append(content)

            if len(content) >= 5000:
                self.results_text.append("\n... (内容已截断)")

        except Exception as e:
            self.results_text.clear()
            self.results_text.append(f"无法预览文件: {file_path}\n错误: {str(e)}")

    def smart_select_files(self):
        """智能选择代码文件"""
        if not self.selection_manager:
            return

        try:
            selected_count, filtered_count = self.selection_manager.smart_select_code_files()
            self.file_tree.update_selection_states()

            # 更新状态显示
            summary = self.selection_manager.get_smart_selection_summary()
            self.status_label.setText(summary)

            self.logger.info(f"智能选择完成: 选中 {selected_count} 个项目，过滤 {filtered_count} 个项目")

        except Exception as e:
            self.logger.error(f"智能选择失败: {e}")
            self.status_label.setText("智能选择失败")

    def select_all_files(self):
        """选择所有文件"""
        self.file_tree.select_all_items()
        summary = self.selection_manager.get_selection_summary()
        self.status_label.setText(summary)

    def deselect_all_files(self):
        """取消选择所有文件"""
        self.file_tree.deselect_all_items()
        self.status_label.setText("已取消选择所有文件")

    def invert_file_selection(self):
        """反选文件"""
        self.file_tree.invert_selection()
        summary = self.selection_manager.get_selection_summary()
        self.status_label.setText(summary)

    def expand_all_items(self):
        """展开所有文件树项目"""
        try:
            # 记录展开前的项目数量
            total_items = self._count_tree_items()

            self.file_tree.expandAll()

            # 更新状态
            expanded_items = self._count_expanded_items()
            self.status_label.setText(f"已展开所有目录 ({expanded_items} 个目录)")
            self.logger.debug(f"文件树已全部展开: {expanded_items} 个目录")

        except Exception as e:
            self.logger.error(f"展开文件树失败: {e}")
            self.status_label.setText("展开文件树失败")

    def collapse_all_items(self):
        """折叠所有文件树项目"""
        try:
            # 记录折叠前的项目数量
            expanded_before = self._count_expanded_items()

            self.file_tree.collapseAll()

            # 保持根节点展开
            if self.file_tree.topLevelItemCount() > 0:
                root_item = self.file_tree.topLevelItem(0)
                if root_item:
                    root_item.setExpanded(True)

            # 更新状态
            self.status_label.setText(f"已折叠所有目录 (折叠了 {expanded_before} 个目录)")
            self.logger.debug(f"文件树已全部折叠: 折叠了 {expanded_before} 个目录")

        except Exception as e:
            self.logger.error(f"折叠文件树失败: {e}")
            self.status_label.setText("折叠文件树失败")

    def _count_tree_items(self):
        """统计文件树中的项目总数"""
        def count_items(item):
            count = 1
            for i in range(item.childCount()):
                count += count_items(item.child(i))
            return count

        total = 0
        for i in range(self.file_tree.topLevelItemCount()):
            total += count_items(self.file_tree.topLevelItem(i))
        return total

    def _count_expanded_items(self):
        """统计展开的目录数量"""
        def count_expanded(item):
            count = 1 if item.isExpanded() and item.childCount() > 0 else 0
            for i in range(item.childCount()):
                count += count_expanded(item.child(i))
            return count

        total = 0
        for i in range(self.file_tree.topLevelItemCount()):
            total += count_expanded(self.file_tree.topLevelItem(i))
        return total

    def smart_expand_items(self):
        """智能展开：只展开包含选中文件的目录"""
        if not self.selection_manager:
            self.status_label.setText("请先选择项目文件夹")
            return

        try:
            # 先折叠所有项目
            self.file_tree.collapseAll()

            # 获取选中的文件路径
            selected_files = self.selection_manager.get_selected_files()
            if not selected_files:
                self.status_label.setText("没有选中的文件，无法智能展开")
                return

            # 展开包含选中文件的目录路径
            expanded_count = 0
            for file_path in selected_files:
                expanded_count += self._expand_path_to_file(file_path)

            # 始终展开根节点
            if self.file_tree.topLevelItemCount() > 0:
                root_item = self.file_tree.topLevelItem(0)
                if root_item:
                    root_item.setExpanded(True)
                    expanded_count += 1

            self.status_label.setText(f"智能展开完成，展开了 {expanded_count} 个目录")
            self.logger.debug(f"智能展开完成: 展开了 {expanded_count} 个目录")

        except Exception as e:
            self.logger.error(f"智能展开失败: {e}")
            self.status_label.setText("智能展开失败")

    def _expand_path_to_file(self, file_path: str) -> int:
        """展开到指定文件的路径"""
        from pathlib import Path

        expanded_count = 0
        file_path_obj = Path(file_path)

        # 获取文件的所有父目录
        parent_paths = []
        current_path = file_path_obj.parent
        while current_path != current_path.parent:  # 直到根目录
            parent_paths.append(str(current_path))
            current_path = current_path.parent

        # 从根到叶子展开每个目录
        for parent_path in reversed(parent_paths):
            item = self._find_tree_item_by_path(parent_path)
            if item and not item.isExpanded():
                item.setExpanded(True)
                expanded_count += 1

        return expanded_count

    def _find_tree_item_by_path(self, path: str):
        """根据路径查找树项目"""
        def search_item(item, target_path):
            # 获取项目的路径数据
            item_path = item.data(0, Qt.UserRole)
            if item_path == target_path:
                return item

            # 递归搜索子项目
            for i in range(item.childCount()):
                result = search_item(item.child(i), target_path)
                if result:
                    return result
            return None

        # 从所有顶级项目开始搜索
        for i in range(self.file_tree.topLevelItemCount()):
            result = search_item(self.file_tree.topLevelItem(i), path)
            if result:
                return result
        return None

    def on_file_selection_changed(self):
        """文件选择状态改变处理"""
        if self.selection_manager:
            # 使用智能选择摘要，显示更详细的信息
            summary = self.selection_manager.get_smart_selection_summary()
            self.status_label.setText(summary)

    def start_analysis(self):
        """开始代码分析"""
        if not self.current_project_path:
            QMessageBox.warning(self, "警告", "请先选择项目文件夹")
            return

        if self.analysis_worker and self.analysis_worker.isRunning():
            QMessageBox.information(self, "提示", "分析正在进行中，请稍候")
            return

        # 获取选中的文件列表
        selected_files = self.selection_manager.get_selected_files()
        if not selected_files:
            QMessageBox.warning(self, "警告", "请至少选择一个文件进行分析")
            return

        # 创建分析工作线程
        enable_antlr = self.enable_antlr.isChecked()
        self.analysis_worker = AnalysisWorker(self.current_project_path, self.analyzer, enable_antlr, selected_files)

        # 连接信号
        self.analysis_worker.progress_updated.connect(self.on_analysis_progress)
        self.analysis_worker.analysis_completed.connect(self.on_analysis_completed)
        self.analysis_worker.error_occurred.connect(self.on_analysis_error)

        # 更新界面状态
        self.analyze_btn.setText("取消分析")
        self.analyze_btn.clicked.disconnect()
        self.analyze_btn.clicked.connect(self.cancel_analysis)

        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)

        # 启动分析
        self.analysis_worker.start()
        self.logger.info(f"开始分析项目: {self.current_project_path}")

    def cancel_analysis(self):
        """取消分析"""
        if self.analysis_worker and self.analysis_worker.isRunning():
            self.analysis_worker.cancel()
            self.analysis_worker.wait(3000)  # 等待3秒

        self.reset_analysis_ui()
        self.status_label.setText("分析已取消")

    def reset_analysis_ui(self):
        """重置分析界面状态"""
        self.analyze_btn.setText("开始分析")
        self.analyze_btn.clicked.disconnect()
        self.analyze_btn.clicked.connect(self.start_analysis)

        self.progress_bar.setVisible(False)
        self.progress_bar.setValue(0)

    def on_analysis_progress(self, percentage: int, message: str):
        """分析进度更新"""
        self.progress_bar.setValue(percentage)
        self.status_label.setText(message)

    def on_analysis_completed(self, results: dict):
        """分析完成处理"""
        self.analysis_results = results
        self.reset_analysis_ui()

        # 显示分析结果
        self.display_analysis_results()

        # 启用导出按钮
        self.export_btn.setEnabled(True)

        self.status_label.setText(f"分析完成，共分析 {len(results)} 个文件")
        self.logger.info(f"项目分析完成，文件数: {len(results)}")

    def on_analysis_error(self, error_message: str):
        """分析错误处理"""
        self.reset_analysis_ui()
        QMessageBox.critical(self, "分析错误", f"分析过程中发生错误:\n{error_message}")
        self.status_label.setText("分析失败")
        self.logger.error(f"分析失败: {error_message}")

    def display_analysis_results(self):
        """显示分析结果"""
        if not self.analysis_results:
            return

        self.results_text.clear()

        # 统计信息
        total_files = len(self.analysis_results)
        total_lines = sum(result.line_count for result in self.analysis_results.values() if result)
        total_symbols = sum(len(result.symbols) for result in self.analysis_results.values() if result)

        # 语言统计
        language_stats = {}
        for result in self.analysis_results.values():
            if result:
                lang = result.language
                language_stats[lang] = language_stats.get(lang, 0) + 1

        # 显示统计信息
        self.results_text.append("📊 分析结果统计")
        self.results_text.append("=" * 50)
        self.results_text.append(f"总文件数: {total_files}")
        self.results_text.append(f"总代码行数: {total_lines:,}")
        self.results_text.append(f"总符号数: {total_symbols}")
        self.results_text.append("")

        # 语言分布
        self.results_text.append("📈 语言分布:")
        for lang, count in sorted(language_stats.items(), key=lambda x: x[1], reverse=True):
            percentage = (count / total_files) * 100
            self.results_text.append(f"  {lang}: {count} 个文件 ({percentage:.1f}%)")

        self.results_text.append("")

        # 符号统计
        symbol_stats = {}
        for result in self.analysis_results.values():
            if result and result.symbols:
                for symbol in result.symbols:
                    symbol_type = symbol.type
                    symbol_stats[symbol_type] = symbol_stats.get(symbol_type, 0) + 1

        if symbol_stats:
            self.results_text.append("🔍 符号类型分布:")
            for symbol_type, count in sorted(symbol_stats.items(), key=lambda x: x[1], reverse=True):
                self.results_text.append(f"  {symbol_type}: {count}")

        self.results_text.append("")
        self.results_text.append("✅ 分析完成！可以在'导出设置'标签页中导出结果。")

        # 切换到结果标签页
        self.tab_widget.setCurrentIndex(0)

    def export_results(self):
        """导出分析结果"""
        if not self.analysis_results:
            QMessageBox.warning(self, "警告", "没有可导出的分析结果，请先进行代码分析")
            return

        # 获取导出设置
        export_format = self.export_format.currentText()

        # 选择输出目录
        output_dir = QFileDialog.getExistingDirectory(
            self,
            "选择导出目录",
            self.config_manager.get('export.output_directory', str(Path.home()))
        )

        if not output_dir:
            return

        try:
            # 获取项目名称
            project_name = Path(self.current_project_path).name if self.current_project_path else "project"

            # 准备包含选项
            include_options = {
                'file_tree': self.include_file_tree.isChecked(),
                'symbols': self.include_symbols.isChecked(),
                'imports': self.include_imports.isChecked(),
                'source_code': self.include_source_code.isChecked(),
                'comments': True,
                'statistics': True,
                'quality_analysis': True
            }

            # 根据格式导出
            if export_format == "llmtxt":
                output_path = self.exporter.export_to_llmtxt(
                    self.analysis_results, project_name, output_dir, include_options
                )
            elif export_format == "markdown":
                output_path = self.exporter.export_markdown(
                    self.analysis_results, project_name, output_dir, include_options
                )
            elif export_format == "repo_map":
                output_path = self.exporter.export_to_repo_map(
                    self.analysis_results, project_name, output_dir
                )
            elif export_format == "yaml":
                output_path = self.exporter.export_to_yaml(
                    self.analysis_results, project_name, output_dir
                )
            else:
                QMessageBox.warning(self, "警告", f"不支持的导出格式: {export_format}")
                return

            # 保存输出目录设置
            self.config_manager.set('export.output_directory', output_dir)
            self.config_manager.save()

            # 显示成功消息
            QMessageBox.information(
                self,
                "导出成功",
                f"分析结果已导出到:\n{output_path}\n\n是否打开文件所在目录？",
                QMessageBox.Yes | QMessageBox.No
            )

            # 可选择打开文件所在目录
            reply = QMessageBox.question(
                self,
                "打开目录",
                "是否打开文件所在目录？",
                QMessageBox.Yes | QMessageBox.No
            )

            if reply == QMessageBox.Yes:
                import subprocess
                import platform

                if platform.system() == "Windows":
                    subprocess.run(["explorer", "/select,", output_path])
                elif platform.system() == "Darwin":  # macOS
                    subprocess.run(["open", "-R", output_path])
                else:  # Linux
                    subprocess.run(["xdg-open", str(Path(output_path).parent)])

            self.status_label.setText(f"导出完成: {Path(output_path).name}")

        except Exception as e:
            QMessageBox.critical(self, "导出错误", f"导出过程中发生错误:\n{str(e)}")
            self.logger.error(f"导出失败: {e}")

    def show_about(self):
        """显示关于对话框"""
        QMessageBox.about(
            self,
            "关于 AI代码上下文分析工具",
            """
            <h3>AI代码上下文分析工具 v1.0.0</h3>
            <p>基于Tree-sitter和ANTLR的多语言代码分析工具</p>
            <p>支持165+种编程语言的语法分析和符号提取</p>
            <p>导出AI友好的格式用于训练和分析</p>
            <br>
            <p><b>技术栈:</b></p>
            <ul>
            <li>Python 3.10+</li>
            <li>PySide6 (Qt界面)</li>
            <li>py-tree-sitter (代码解析)</li>
            <li>tree-sitter-language-pack (多语言支持)</li>
            </ul>
            <br>
            <p>© 2024 CodeAnalyzer Team</p>
            """
        )

    def load_settings(self):
        """加载窗口设置"""
        try:
            # 窗口几何
            geometry = self.config_manager.get('application.window_geometry')
            if geometry:
                self.resize(geometry.get('width', 1200), geometry.get('height', 800))
                self.move(geometry.get('x', 100), geometry.get('y', 100))

            # 主题设置（固定为浅色主题）
            self.apply_theme('light')

        except Exception as e:
            self.logger.warning(f"加载设置失败: {e}")

    def save_settings(self):
        """保存窗口设置"""
        try:
            # 保存窗口几何
            geometry = {
                'width': self.width(),
                'height': self.height(),
                'x': self.x(),
                'y': self.y()
            }
            self.config_manager.set('application.window_geometry', geometry)
            self.config_manager.save()

        except Exception as e:
            self.logger.warning(f"保存设置失败: {e}")

    def apply_light_theme(self):
        """应用浅色主题（移除了深色主题功能）"""
        self.config_manager.set('application.theme', 'light')
        self.config_manager.save()
        self.apply_theme('light')
        self.status_label.setText("应用浅色主题")

    def apply_theme(self, theme: str):
        """应用主题（使用系统默认样式为主）"""
        # 使用最小化的样式，主要依赖系统默认样式
        self.setStyleSheet("""
                /* 只保留必要的样式调整 */
                QTextEdit {
                    font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
                    font-size: 10pt;
                }

                /* 让文件树使用系统默认的复选框样式 */
                QTreeWidget {
                    alternate-background-color: palette(alternate-base);
                    show-decoration-selected: 1;
                }

                /* 保持GroupBox标题的颜色突出 */
                QGroupBox::title {
                    color: #0078d4;
                    font-weight: bold;
                }

                /* 进度条保持一致的颜色 */
                QProgressBar::chunk {
                    background-color: #0078d4;
                }
            """)

    def closeEvent(self, event):
        """窗口关闭事件"""
        # 停止分析线程
        if self.analysis_worker and self.analysis_worker.isRunning():
            self.analysis_worker.cancel()
            self.analysis_worker.wait(3000)

        # 停止文件监控
        self.file_manager.stop_file_watching()

        # 保存文件选择状态
        if self.current_project_path:
            self.selection_manager.save_selection_state(self.current_project_path)

        # 保存设置
        self.save_settings()

        event.accept()

    def show_filter_config(self):
        """显示智能过滤配置对话框"""
        try:
            dialog = FilterConfigDialog(self.config_manager, self)
            dialog.config_changed.connect(self.on_filter_config_changed)

            if dialog.exec() == QDialog.Accepted:
                self.logger.info("过滤配置已更新")

        except Exception as e:
            self.logger.error(f"显示过滤配置对话框失败: {e}")
            QMessageBox.critical(self, "错误", f"显示配置对话框失败:\n{str(e)}")

    def on_filter_config_changed(self):
        """过滤配置改变处理"""
        self.status_label.setText("过滤配置已更新，重新选择项目后生效")
