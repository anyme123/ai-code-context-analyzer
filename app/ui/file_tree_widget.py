#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
带复选框的文件树控件

扩展QTreeWidget，支持文件选择功能和层级联动
"""

from typing import Optional, Dict, List, Set
from pathlib import Path

from PySide6.QtWidgets import (
    QTreeWidget, QTreeWidgetItem, QHeaderView, QMenu, QMessageBox
)
from PySide6.QtCore import Qt, Signal, QPoint
from PySide6.QtGui import QAction, QIcon

from app.core.file_selection import FileSelectionManager, SelectionState
from app.utils.logger import LoggerMixin


class FileTreeItem(QTreeWidgetItem):
    """自定义文件树项目"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.file_path = ""
        self.is_directory = False
        self.file_size = 0
        
        # 设置复选框
        self.setFlags(self.flags() | Qt.ItemIsUserCheckable)
        self.setCheckState(0, Qt.Checked)  # 默认选中
    
    def set_file_info(self, file_path: str, is_directory: bool, file_size: int = 0):
        """设置文件信息"""
        self.file_path = file_path
        self.is_directory = is_directory
        self.file_size = file_size
        
        # 设置显示文本和图标
        path_obj = Path(file_path)
        if is_directory:
            self.setText(0, f"📁 {path_obj.name}")
        else:
            self.setText(0, f"📄 {path_obj.name}")
        
        # 设置工具提示
        self.setToolTip(0, file_path)
        
        # 存储路径数据
        self.setData(0, Qt.UserRole, file_path)


class SelectableFileTreeWidget(QTreeWidget, LoggerMixin):
    """带选择功能的文件树控件"""
    
    # 信号定义
    selection_changed = Signal()  # 选择状态改变
    item_double_clicked = Signal(str)  # 项目双击
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.selection_manager: Optional[FileSelectionManager] = None
        self._updating_selection = False  # 防止递归更新
        
        self.init_ui()
        self.setup_connections()
    
    def init_ui(self):
        """初始化UI"""
        # 设置表头
        self.setHeaderLabel("文件")
        self.header().setSectionResizeMode(QHeaderView.ResizeToContents)
        
        # 设置选择模式
        self.setSelectionMode(QTreeWidget.ExtendedSelection)
        
        # 启用右键菜单
        self.setContextMenuPolicy(Qt.CustomContextMenu)
    
    def setup_connections(self):
        """设置信号连接"""
        self.itemChanged.connect(self._on_item_changed)
        self.itemDoubleClicked.connect(self._on_item_double_clicked)
        self.customContextMenuRequested.connect(self._show_context_menu)
    
    def set_selection_manager(self, selection_manager: FileSelectionManager):
        """设置选择管理器"""
        self.selection_manager = selection_manager
    
    def add_file_item(self, file_path: str, is_directory: bool = False, 
                     file_size: int = 0, parent_item: Optional[FileTreeItem] = None) -> FileTreeItem:
        """
        添加文件项目
        
        Args:
            file_path: 文件路径
            is_directory: 是否为目录
            file_size: 文件大小
            parent_item: 父项目
            
        Returns:
            创建的文件树项目
        """
        # 创建树项目
        if parent_item:
            item = FileTreeItem(parent_item)
        else:
            item = FileTreeItem(self)
        
        # 设置文件信息
        item.set_file_info(file_path, is_directory, file_size)
        
        # 添加到选择管理器
        if self.selection_manager:
            parent_path = parent_item.file_path if parent_item else None
            # 确保父项已经在选择管理器中
            if parent_path and parent_path not in self.selection_manager._selections:
                # 如果父项不存在，先添加父项
                parent_is_dir = parent_item.is_directory if parent_item else True
                parent_size = parent_item.file_size if parent_item else 0
                self.selection_manager.add_file(parent_path, parent_is_dir, parent_size)

            self.selection_manager.add_file(file_path, is_directory, file_size, parent_path)
        
        return item
    
    def update_selection_states(self):
        """更新所有项目的选择状态"""
        if not self.selection_manager:
            return

        self._updating_selection = True
        try:
            # 批量更新以提高性能
            self.setUpdatesEnabled(False)
            self._update_item_selection_recursive(self.invisibleRootItem())
        finally:
            self.setUpdatesEnabled(True)
            self._updating_selection = False
    
    def _update_item_selection_recursive(self, item: QTreeWidgetItem):
        """递归更新项目选择状态"""
        for i in range(item.childCount()):
            child = item.child(i)
            if isinstance(child, FileTreeItem):
                # 获取选择状态
                state = self.selection_manager.get_selection_state(child.file_path)
                
                # 更新复选框状态
                if state == SelectionState.CHECKED:
                    child.setCheckState(0, Qt.Checked)
                elif state == SelectionState.UNCHECKED:
                    child.setCheckState(0, Qt.Unchecked)
                else:  # PARTIAL
                    child.setCheckState(0, Qt.PartiallyChecked)
            
            # 递归处理子项
            self._update_item_selection_recursive(child)
    
    def _on_item_changed(self, item: QTreeWidgetItem, column: int):
        """项目状态改变处理"""
        if self._updating_selection or not isinstance(item, FileTreeItem):
            return
        
        if column == 0 and self.selection_manager:
            # 获取新的选择状态
            check_state = item.checkState(0)
            if check_state == Qt.Checked:
                new_state = SelectionState.CHECKED
            elif check_state == Qt.Unchecked:
                new_state = SelectionState.UNCHECKED
            else:
                new_state = SelectionState.PARTIAL
            
            # 更新选择管理器
            self.selection_manager.set_selection_state(item.file_path, new_state)
            
            # 更新UI显示
            self.update_selection_states()
            
            # 发送信号
            self.selection_changed.emit()
    
    def _on_item_double_clicked(self, item: QTreeWidgetItem, column: int):
        """项目双击处理"""
        if isinstance(item, FileTreeItem):
            self.item_double_clicked.emit(item.file_path)
    
    def _show_context_menu(self, position: QPoint):
        """显示右键菜单"""
        item = self.itemAt(position)
        if not isinstance(item, FileTreeItem):
            return
        
        menu = QMenu(self)
        
        # 选择相关操作
        if item.is_directory:
            select_all_action = QAction("选择此文件夹及所有子项", self)
            select_all_action.triggered.connect(
                lambda: self._select_directory_recursive(item, True)
            )
            menu.addAction(select_all_action)
            
            deselect_all_action = QAction("取消选择此文件夹及所有子项", self)
            deselect_all_action.triggered.connect(
                lambda: self._select_directory_recursive(item, False)
            )
            menu.addAction(deselect_all_action)
        else:
            toggle_action = QAction("切换选择状态", self)
            toggle_action.triggered.connect(lambda: self._toggle_item_selection(item))
            menu.addAction(toggle_action)
        
        menu.addSeparator()
        
        # 文件操作
        if not item.is_directory:
            open_action = QAction("预览文件", self)
            open_action.triggered.connect(lambda: self.item_double_clicked.emit(item.file_path))
            menu.addAction(open_action)
        
        # 显示菜单
        menu.exec(self.mapToGlobal(position))
    
    def _select_directory_recursive(self, item: FileTreeItem, select: bool):
        """递归选择/取消选择目录"""
        if not self.selection_manager:
            return
        
        state = SelectionState.CHECKED if select else SelectionState.UNCHECKED
        self.selection_manager.set_selection_state(item.file_path, state)
        self.update_selection_states()
        self.selection_changed.emit()
    
    def _toggle_item_selection(self, item: FileTreeItem):
        """切换项目选择状态"""
        if not self.selection_manager:
            return
        
        current_state = self.selection_manager.get_selection_state(item.file_path)
        new_state = (SelectionState.UNCHECKED if current_state == SelectionState.CHECKED 
                    else SelectionState.CHECKED)
        
        self.selection_manager.set_selection_state(item.file_path, new_state)
        self.update_selection_states()
        self.selection_changed.emit()
    
    def select_all_items(self):
        """选择所有项目"""
        if self.selection_manager:
            self.selection_manager.select_all()
            self.update_selection_states()
            self.selection_changed.emit()
    
    def deselect_all_items(self):
        """取消选择所有项目"""
        if self.selection_manager:
            self.selection_manager.deselect_all()
            self.update_selection_states()
            self.selection_changed.emit()
    
    def invert_selection(self):
        """反选所有项目"""
        if self.selection_manager:
            self.selection_manager.invert_selection()
            self.update_selection_states()
            self.selection_changed.emit()
    
    def get_selected_files(self) -> List[str]:
        """获取选中的文件列表"""
        if self.selection_manager:
            return self.selection_manager.get_selected_files()
        return []
    
    def get_selected_directories(self) -> List[str]:
        """获取选中的目录列表"""
        if self.selection_manager:
            return self.selection_manager.get_selected_directories()
        return []
    
    def clear_tree(self):
        """清空文件树"""
        self.clear()
        if self.selection_manager:
            self.selection_manager._selections.clear()
            self.selection_manager._file_sizes.clear()
