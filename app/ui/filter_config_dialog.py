#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能过滤配置对话框

允许用户自定义文件过滤规则
"""

from typing import Set
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget,
    QListWidget, QListWidgetItem, QPushButton, QLineEdit,
    QLabel, QMessageBox, QGroupBox, QTextEdit, QSplitter
)
from PySide6.QtCore import Qt, Signal

from app.core.config import ConfigManager
from app.utils.logger import LoggerMixin


class FilterConfigDialog(QDialog, LoggerMixin):
    """智能过滤配置对话框"""

    # 信号定义
    config_changed = Signal()  # 配置改变信号

    def __init__(self, config_manager: ConfigManager, parent=None):
        super().__init__(parent)
        self.config_manager = config_manager

        # 备份原始配置
        self.original_config = {
            'directories': config_manager.get('parsing.ignore_patterns.directories', []).copy(),
            'files': config_manager.get('parsing.ignore_patterns.files', []).copy(),
            'extensions': config_manager.get('parsing.include_extensions', []).copy()
        }
        
        self.init_ui()
        self.load_config()
    
    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle("智能过滤配置")
        self.setMinimumSize(800, 600)
        self.setModal(True)
        
        layout = QVBoxLayout(self)
        
        # 说明文本
        info_label = QLabel(
            "配置智能文件过滤规则。智能全选时会自动排除这些文件和目录。\n"
            "支持通配符：* 匹配任意字符，? 匹配单个字符"
        )
        info_label.setWordWrap(True)
        info_label.setStyleSheet("color: #666; margin: 10px; padding: 10px; background-color: #f0f0f0; border-radius: 5px;")
        layout.addWidget(info_label)
        
        # 创建选项卡
        tab_widget = QTabWidget()
        layout.addWidget(tab_widget)
        
        # 排除的目录
        self.directories_tab = self.create_list_tab(
            "排除的目录",
            "这些目录及其子目录将被排除",
            ["node_modules", "__pycache__", ".git", "build", "dist"]
        )
        tab_widget.addTab(self.directories_tab, "排除目录")

        # 排除的文件模式
        self.files_tab = self.create_list_tab(
            "排除的文件模式",
            "匹配这些模式的文件将被排除（支持通配符）",
            ["*.pyc", "*.class", "*.log", "package-lock.json"]
        )
        tab_widget.addTab(self.files_tab, "排除文件")

        # 包含的文件扩展名
        self.extensions_tab = self.create_list_tab(
            "包含的文件扩展名",
            "只有这些扩展名的文件会被包含（不带点号）",
            ["py", "js", "java", "cpp", "html", "css"]
        )
        tab_widget.addTab(self.extensions_tab, "包含扩展名")
        
        # 按钮区域
        button_layout = QHBoxLayout()
        
        # 重置按钮
        reset_btn = QPushButton("重置为默认")
        reset_btn.clicked.connect(self.reset_to_default)
        button_layout.addWidget(reset_btn)
        
        button_layout.addStretch()
        
        # 取消和确定按钮
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(cancel_btn)
        
        ok_btn = QPushButton("确定")
        ok_btn.clicked.connect(self.accept)
        ok_btn.setDefault(True)
        button_layout.addWidget(ok_btn)
        
        layout.addLayout(button_layout)
    
    def create_list_tab(self, title: str, description: str, examples: list) -> QWidget:
        """创建列表配置选项卡"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # 描述
        desc_label = QLabel(description)
        desc_label.setWordWrap(True)
        layout.addWidget(desc_label)
        
        # 分割器
        splitter = QSplitter(Qt.Horizontal)
        layout.addWidget(splitter)
        
        # 左侧：当前规则列表
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.addWidget(QLabel("当前规则:"))
        
        list_widget = QListWidget()
        list_widget.setSelectionMode(QListWidget.ExtendedSelection)
        left_layout.addWidget(list_widget)
        
        # 删除按钮
        remove_btn = QPushButton("删除选中")
        remove_btn.clicked.connect(lambda: self.remove_selected_items(list_widget))
        left_layout.addWidget(remove_btn)
        
        splitter.addWidget(left_widget)
        
        # 右侧：添加新规则
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.addWidget(QLabel("添加新规则:"))
        
        # 输入框
        input_edit = QLineEdit()
        input_edit.setPlaceholderText("输入新规则...")
        right_layout.addWidget(input_edit)
        
        # 添加按钮
        add_btn = QPushButton("添加")
        add_btn.clicked.connect(lambda: self.add_new_item(list_widget, input_edit))
        right_layout.addWidget(add_btn)
        
        # 示例
        right_layout.addWidget(QLabel("示例:"))
        examples_text = QTextEdit()
        examples_text.setPlainText("\n".join(examples))
        examples_text.setMaximumHeight(150)
        examples_text.setReadOnly(True)
        right_layout.addWidget(examples_text)
        
        right_layout.addStretch()
        splitter.addWidget(right_widget)
        
        # 设置分割器比例
        splitter.setSizes([400, 300])
        
        # 连接回车键
        input_edit.returnPressed.connect(lambda: self.add_new_item(list_widget, input_edit))
        
        # 存储控件引用
        setattr(widget, 'list_widget', list_widget)
        setattr(widget, 'input_edit', input_edit)
        
        return widget
    
    def add_new_item(self, list_widget: QListWidget, input_edit: QLineEdit):
        """添加新项目"""
        text = input_edit.text().strip()
        if not text:
            return
        
        # 检查是否已存在
        for i in range(list_widget.count()):
            if list_widget.item(i).text() == text:
                QMessageBox.information(self, "提示", f"规则 '{text}' 已存在")
                return
        
        # 添加新项目
        list_widget.addItem(text)
        input_edit.clear()
        
        self.logger.debug(f"添加新过滤规则: {text}")
    
    def remove_selected_items(self, list_widget: QListWidget):
        """删除选中的项目"""
        selected_items = list_widget.selectedItems()
        if not selected_items:
            return
        
        for item in selected_items:
            row = list_widget.row(item)
            list_widget.takeItem(row)
            self.logger.debug(f"删除过滤规则: {item.text()}")
    
    def load_config(self):
        """加载配置到界面"""
        # 加载排除的目录
        directories = self.config_manager.get('parsing.ignore_patterns.directories', [])
        self.load_items_to_list(self.directories_tab.list_widget, directories)

        # 加载排除的文件模式
        files = self.config_manager.get('parsing.ignore_patterns.files', [])
        self.load_items_to_list(self.files_tab.list_widget, files)

        # 加载包含的扩展名
        extensions = self.config_manager.get('parsing.include_extensions', [])
        self.load_items_to_list(self.extensions_tab.list_widget, extensions)
    
    def load_items_to_list(self, list_widget: QListWidget, items: list):
        """将项目加载到列表控件"""
        list_widget.clear()
        for item in sorted(items):
            list_widget.addItem(item)

    def save_config(self):
        """保存配置"""
        # 保存排除的目录
        directories = self.get_items_from_list(self.directories_tab.list_widget)
        self.config_manager.set('parsing.ignore_patterns.directories', directories)

        # 保存排除的文件模式
        files = self.get_items_from_list(self.files_tab.list_widget)
        self.config_manager.set('parsing.ignore_patterns.files', files)

        # 保存包含的扩展名
        extensions = self.get_items_from_list(self.extensions_tab.list_widget)
        self.config_manager.set('parsing.include_extensions', extensions)

        # 保存配置
        self.config_manager.save()

    def get_items_from_list(self, list_widget: QListWidget) -> list:
        """从列表控件获取项目"""
        items = []
        for i in range(list_widget.count()):
            items.append(list_widget.item(i).text())
        return items
    
    def reset_to_default(self):
        """重置为默认配置"""
        reply = QMessageBox.question(
            self, "确认重置",
            "确定要重置为默认配置吗？这将丢失所有自定义规则。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            # 重置为默认配置
            default_config = self.config_manager.get_default_config()
            self.config_manager.set('parsing.ignore_patterns.directories',
                                   default_config['parsing']['ignore_patterns']['directories'])
            self.config_manager.set('parsing.ignore_patterns.files',
                                   default_config['parsing']['ignore_patterns']['files'])
            self.config_manager.set('parsing.include_extensions',
                                   default_config['parsing']['include_extensions'])
            self.load_config()
            self.logger.info("已重置过滤配置为默认值")
    
    def accept(self):
        """确定按钮处理"""
        self.save_config()
        self.config_changed.emit()
        super().accept()

    def reject(self):
        """取消按钮处理"""
        # 恢复原始配置
        self.config_manager.set('parsing.ignore_patterns.directories', self.original_config['directories'])
        self.config_manager.set('parsing.ignore_patterns.files', self.original_config['files'])
        self.config_manager.set('parsing.include_extensions', self.original_config['extensions'])
        super().reject()
