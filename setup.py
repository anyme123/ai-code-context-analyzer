#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI代码上下文分析工具 - 安装脚本

自动安装依赖包并设置开发环境
"""

import os
import sys
import subprocess
import platform
from pathlib import Path


def check_python_version():
    """检查Python版本"""
    if sys.version_info < (3, 8):
        print("❌ 错误: 需要Python 3.8或更高版本")
        print(f"当前版本: {sys.version}")
        return False
    
    print(f"✅ Python版本检查通过: {sys.version}")
    return True


def install_requirements():
    """安装依赖包"""
    print("📦 开始安装依赖包...")
    
    requirements_file = Path(__file__).parent / "requirements.txt"
    
    if not requirements_file.exists():
        print("❌ 错误: requirements.txt 文件不存在")
        return False
    
    try:
        # 升级pip
        print("⬆️ 升级pip...")
        subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "pip"], 
                      check=True, capture_output=True)
        
        # 安装依赖
        print("📥 安装项目依赖...")
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", str(requirements_file)], 
                      check=True)
        
        print("✅ 依赖包安装完成")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ 安装依赖包失败: {e}")
        return False


def check_dependencies():
    """检查关键依赖是否安装成功"""
    print("🔍 检查依赖包...")
    
    required_packages = [
        ('PySide6', 'PySide6'),
        ('tree_sitter', 'py-tree-sitter'),
        ('tree_sitter_language_pack', 'tree-sitter-language-pack'),
        ('yaml', 'PyYAML'),
        ('chardet', 'chardet')
    ]
    
    missing_packages = []
    
    for package_name, pip_name in required_packages:
        try:
            __import__(package_name)
            print(f"  ✅ {pip_name}")
        except ImportError:
            print(f"  ❌ {pip_name}")
            missing_packages.append(pip_name)
    
    if missing_packages:
        print(f"\n❌ 缺少以下依赖包: {', '.join(missing_packages)}")
        return False
    
    print("✅ 所有依赖包检查通过")
    return True


def create_directories():
    """创建必要的目录"""
    print("📁 创建项目目录...")
    
    directories = [
        "exports",
        "logs",
        "app/resources/icons",
        "app/resources/templates",
        "app/resources/locales"
    ]
    
    project_root = Path(__file__).parent
    
    for directory in directories:
        dir_path = project_root / directory
        dir_path.mkdir(parents=True, exist_ok=True)
        print(f"  📂 {directory}")
    
    print("✅ 目录创建完成")


def run_tests():
    """运行核心功能测试"""
    print("🧪 运行核心功能测试...")
    
    test_script = Path(__file__).parent / "test_core.py"
    
    if not test_script.exists():
        print("⚠️ 警告: 测试脚本不存在，跳过测试")
        return True
    
    try:
        result = subprocess.run([sys.executable, str(test_script)], 
                              capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0:
            print("✅ 核心功能测试通过")
            return True
        else:
            print("❌ 核心功能测试失败")
            print("错误输出:")
            print(result.stderr)
            return False
            
    except subprocess.TimeoutExpired:
        print("⏰ 测试超时")
        return False
    except Exception as e:
        print(f"❌ 测试执行失败: {e}")
        return False


def show_usage():
    """显示使用说明"""
    print("\n" + "="*60)
    print("🎉 AI代码上下文分析工具安装完成！")
    print("="*60)
    print()
    print("📖 使用方法:")
    print("  1. 运行GUI应用:")
    print("     python main.py")
    print()
    print("  2. 运行核心功能测试:")
    print("     python test_core.py")
    print()
    print("📁 项目结构:")
    print("  ├── main.py              # 主程序入口")
    print("  ├── test_core.py         # 核心功能测试")
    print("  ├── config.yaml          # 配置文件")
    print("  ├── requirements.txt     # 依赖包列表")
    print("  ├── app/                 # 应用程序代码")
    print("  │   ├── core/            # 核心业务逻辑")
    print("  │   ├── ui/              # 用户界面")
    print("  │   └── utils/           # 工具函数")
    print("  └── exports/             # 导出文件目录")
    print()
    print("🔧 配置文件:")
    print("  - 全局配置: config.yaml")
    print("  - 用户配置: ~/.codeanalyzer/config.yaml")
    print("  - 项目配置: <项目目录>/.codeanalyzer.yaml")
    print()
    print("📚 支持的编程语言:")
    print("  Python, JavaScript, TypeScript, Java, C++, C, C#, Go,")
    print("  Rust, Ruby, PHP, Swift, Kotlin, Dart, HTML, CSS, SCSS,")
    print("  Vue, Svelte, YAML, JSON, XML, SQL, Bash, Lua, R 等165+种")
    print()
    print("📤 导出格式:")
    print("  - llmtxt: LLM训练友好的文本格式")
    print("  - repo_map: 仓库结构映射JSON格式")
    print("  - yaml: YAML结构化格式")
    print()
    print("💡 提示:")
    print("  - 首次运行可能需要下载语言解析器")
    print("  - 大型项目分析可能需要较长时间")
    print("  - 建议在SSD上运行以获得更好性能")
    print()


def main():
    """主安装函数"""
    print("🚀 AI代码上下文分析工具 - 安装向导")
    print("="*50)
    print()
    
    # 检查Python版本
    if not check_python_version():
        sys.exit(1)
    
    print()
    
    # 安装依赖包
    if not install_requirements():
        print("\n❌ 安装失败，请检查网络连接和权限设置")
        sys.exit(1)
    
    print()
    
    # 检查依赖
    if not check_dependencies():
        print("\n❌ 依赖检查失败，请重新运行安装脚本")
        sys.exit(1)
    
    print()
    
    # 创建目录
    create_directories()
    
    print()
    
    # 运行测试
    test_passed = run_tests()
    
    print()
    
    # 显示使用说明
    show_usage()
    
    if not test_passed:
        print("⚠️ 警告: 部分测试未通过，但基本功能应该可用")
    
    print("\n🎯 准备就绪！现在可以运行 'python main.py' 启动应用")


if __name__ == "__main__":
    main()
