#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI代码上下文分析工具 - 主程序入口

基于Tree-sitter和ANTLR的Windows桌面代码分析工具
支持165+种编程语言，导出AI友好格式
"""

import sys
import os
import logging
from pathlib import Path
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import Qt, QTranslator, QLocale
from PySide6.QtGui import QIcon

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from app.ui.main_window import MainWindow
from app.core.config import ConfigManager
from app.utils.logger import setup_logger


def setup_application():
    """设置应用程序基本配置"""
    # 注意：在Qt 6中，高DPI支持默认启用，不需要手动设置
    
    # 创建应用程序实例
    app = QApplication(sys.argv)
    app.setApplicationName("AI代码上下文分析工具")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("CodeAnalyzer")
    app.setOrganizationDomain("codeanalyzer.local")
    
    # 设置应用程序图标
    icon_path = project_root / "app" / "resources" / "icons" / "app_icon.ico"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))
    
    return app


def setup_internationalization(app, config_manager):
    """设置国际化支持"""
    try:
        language = config_manager.get('application.language', 'zh_CN')
        
        translator = QTranslator()
        locale_path = project_root / "app" / "resources" / "locales"
        
        if language == 'zh_CN':
            translation_file = locale_path / "zh_CN.qm"
        else:
            translation_file = locale_path / "en_US.qm"
        
        if translation_file.exists():
            translator.load(str(translation_file))
            app.installTranslator(translator)
            
    except Exception as e:
        logging.warning(f"国际化设置失败: {e}")


def check_dependencies():
    """检查必要的依赖包是否已安装"""
    required_packages = [
        'tree_sitter',
        'tree_sitter_language_pack',
        'PySide6',
        'yaml',
        'chardet'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        error_msg = f"缺少必要的依赖包: {', '.join(missing_packages)}\n"
        error_msg += "请运行: pip install -r requirements.txt"
        
        QMessageBox.critical(
            None,
            "依赖包缺失",
            error_msg
        )
        return False
    
    return True


def main():
    """主函数"""
    try:
        # 检查依赖包
        if not check_dependencies():
            sys.exit(1)
        
        # 设置日志系统
        setup_logger()
        logging.info("应用程序启动")
        
        # 创建应用程序
        app = setup_application()
        
        # 加载配置
        config_manager = ConfigManager()
        
        # 设置国际化
        setup_internationalization(app, config_manager)
        
        # 创建主窗口
        main_window = MainWindow(config_manager)
        main_window.show()
        
        # 运行应用程序
        exit_code = app.exec()
        
        logging.info(f"应用程序退出，退出码: {exit_code}")
        return exit_code
        
    except Exception as e:
        logging.critical(f"应用程序启动失败: {e}", exc_info=True)
        
        # 显示错误对话框
        if 'app' in locals():
            QMessageBox.critical(
                None,
                "启动错误",
                f"应用程序启动失败:\n{str(e)}"
            )
        
        return 1


if __name__ == "__main__":
    sys.exit(main())
