#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
构建脚本 - 用于生成可执行文件

使用PyInstaller将Python应用程序打包成可执行文件
"""

import os
import sys
import shutil
import subprocess
import time
from pathlib import Path

# 项目信息
APP_NAME = "AI代码上下文分析工具"
APP_VERSION = "1.0.0"
APP_DESCRIPTION = "智能代码上下文分析工具"
APP_AUTHOR = "anyme123"

# 路径配置
PROJECT_ROOT = Path(__file__).parent.parent
MAIN_SCRIPT = PROJECT_ROOT / "main.py"
OUTPUT_DIR = PROJECT_ROOT / "dist"
BUILD_DIR = PROJECT_ROOT / "build"
RELEASE_DIR = PROJECT_ROOT / "release"

def clean_build_dirs():
    """清理构建目录"""
    print("🧹 清理构建目录...")
    
    dirs_to_clean = [BUILD_DIR, OUTPUT_DIR, RELEASE_DIR]
    for dir_path in dirs_to_clean:
        if dir_path.exists():
            try:
                shutil.rmtree(dir_path)
                print(f"   ✅ 已删除: {dir_path}")
            except Exception as e:
                print(f"   ⚠️  删除失败 {dir_path}: {e}")
    
    # 删除spec文件
    spec_files = list(PROJECT_ROOT.glob("*.spec"))
    for spec_file in spec_files:
        try:
            spec_file.unlink()
            print(f"   ✅ 已删除: {spec_file}")
        except Exception as e:
            print(f"   ⚠️  删除失败 {spec_file}: {e}")

def check_dependencies():
    """检查依赖项"""
    print("🔍 检查依赖项...")
    
    required_packages = [
        "PySide6",
        "py-tree-sitter", 
        "tree-sitter-language-pack",
        "chardet",
        "PyYAML",
        "pyinstaller"
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package.replace("-", "_"))
            print(f"   ✅ {package}")
        except ImportError:
            missing_packages.append(package)
            print(f"   ❌ {package} - 未安装")
    
    if missing_packages:
        print(f"\n⚠️  缺少依赖项: {', '.join(missing_packages)}")
        print("请运行以下命令安装:")
        print(f"pip install {' '.join(missing_packages)}")
        return False
    
    return True

def build_executable():
    """构建可执行文件"""
    print("📦 开始构建可执行文件...")
    
    # PyInstaller参数
    cmd = [
        "pyinstaller",
        str(MAIN_SCRIPT),
        "--name", APP_NAME,
        "--onefile",
        "--windowed",
        "--distpath", str(OUTPUT_DIR),
        "--workpath", str(BUILD_DIR),
        "--specpath", str(PROJECT_ROOT),
        "--add-data", f"{PROJECT_ROOT / 'app'};app",
        "--add-data", f"{PROJECT_ROOT / 'config.yaml'};.",
        "--hidden-import", "PySide6.QtCore",
        "--hidden-import", "PySide6.QtWidgets", 
        "--hidden-import", "PySide6.QtGui",
        "--hidden-import", "tree_sitter",
        "--hidden-import", "tree_sitter_language_pack",
        "--hidden-import", "chardet",
        "--hidden-import", "yaml",
        "--exclude-module", "tkinter",
        "--exclude-module", "matplotlib",
        "--exclude-module", "numpy",
        "--exclude-module", "pandas",
        "--clean",
        "--noconfirm",
    ]
    
    print(f"执行命令: {' '.join(cmd)}")
    
    try:
        result = subprocess.run(cmd, cwd=PROJECT_ROOT, capture_output=False, text=True)
        
        if result.returncode == 0:
            print("✅ 构建成功!")
            return True
        else:
            print(f"❌ 构建失败，退出码: {result.returncode}")
            return False
            
    except Exception as e:
        print(f"❌ 构建过程中出错: {e}")
        return False

def create_release_package():
    """创建发布包"""
    print("📦 创建发布包...")
    
    # 创建发布目录
    RELEASE_DIR.mkdir(exist_ok=True)
    
    # 复制可执行文件
    exe_file = OUTPUT_DIR / f"{APP_NAME}.exe"
    if exe_file.exists():
        shutil.copy2(exe_file, RELEASE_DIR)
        print(f"   ✅ 已复制: {exe_file.name}")
    else:
        print(f"   ❌ 找不到可执行文件: {exe_file}")
        return False
    
    # 创建README
    readme_content = f"""# {APP_NAME} v{APP_VERSION}

## 使用说明

1. 双击运行 `{APP_NAME}.exe`
2. 选择要分析的项目文件夹
3. 在文件树中选择要分析的文件
4. 点击"开始分析"进行分析
5. 查看分析结果并导出

## 功能特点

- 🔍 智能代码分析和符号提取
- 📁 交互式文件选择（支持复选框和层级联动）
- 🎯 多语言支持（Python、JavaScript、TypeScript、Java等）
- 📊 详细的代码统计和质量分析
- 📄 多格式导出（Markdown、JSON、HTML、PDF）
- 💾 项目配置和选择状态自动保存

## 系统要求

- Windows 10/11 (64位)
- 4GB RAM (推荐)
- 100MB 可用磁盘空间

## 技术支持

如有问题或建议，请访问：
https://github.com/anyme123/ai-code-context-analyzer

---
版本: {APP_VERSION}
构建时间: {time.strftime('%Y-%m-%d %H:%M:%S')}
"""
    
    readme_path = RELEASE_DIR / "README.txt"
    with open(readme_path, 'w', encoding='utf-8') as f:
        f.write(readme_content)
    print(f"   ✅ 已创建: {readme_path.name}")
    
    # 复制许可证
    license_file = PROJECT_ROOT / "LICENSE"
    if license_file.exists():
        shutil.copy2(license_file, RELEASE_DIR)
        print(f"   ✅ 已复制: LICENSE")
    
    return True

def create_zip_package():
    """创建ZIP发布包"""
    print("🗜️  创建ZIP包...")
    
    timestamp = time.strftime('%Y%m%d_%H%M%S')
    zip_name = f"{APP_NAME}_v{APP_VERSION}_{timestamp}.zip"
    zip_path = PROJECT_ROOT / zip_name
    
    try:
        import zipfile
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for file_path in RELEASE_DIR.rglob('*'):
                if file_path.is_file():
                    arcname = file_path.relative_to(RELEASE_DIR)
                    zipf.write(file_path, arcname)
                    print(f"   📄 已添加: {arcname}")
        
        file_size = zip_path.stat().st_size / (1024 * 1024)
        print(f"   ✅ ZIP包已创建: {zip_name} ({file_size:.1f} MB)")
        return True
        
    except Exception as e:
        print(f"   ❌ 创建ZIP包失败: {e}")
        return False

def get_file_size(file_path):
    """获取文件大小（MB）"""
    try:
        size_bytes = file_path.stat().st_size
        size_mb = size_bytes / (1024 * 1024)
        return f"{size_mb:.1f} MB"
    except:
        return "未知"

def show_build_results():
    """显示构建结果"""
    print("\n" + "="*50)
    print("📊 构建结果")
    print("="*50)
    
    if OUTPUT_DIR.exists():
        exe_files = list(OUTPUT_DIR.glob("*.exe"))
        if exe_files:
            for exe_file in exe_files:
                size = get_file_size(exe_file)
                print(f"✅ 可执行文件: {exe_file.name} ({size})")
                print(f"   路径: {exe_file}")
    
    if RELEASE_DIR.exists():
        print(f"\n📁 发布包内容:")
        for file_path in RELEASE_DIR.iterdir():
            if file_path.is_file():
                size = get_file_size(file_path)
                print(f"   📄 {file_path.name} ({size})")
    
    zip_files = list(PROJECT_ROOT.glob("*.zip"))
    if zip_files:
        print(f"\n📦 ZIP包:")
        for zip_file in zip_files:
            size = get_file_size(zip_file)
            print(f"   🗜️  {zip_file.name} ({size})")

def main():
    """主函数"""
    print("🚀 AI代码上下文分析工具 - 构建脚本")
    print("="*50)
    print(f"应用名称: {APP_NAME}")
    print(f"版本: {APP_VERSION}")
    print(f"作者: {APP_AUTHOR}")
    print()
    
    # 检查依赖项
    if not check_dependencies():
        return False
    
    # 清理构建目录
    clean_build_dirs()
    
    # 构建可执行文件
    if not build_executable():
        return False
    
    # 创建发布包
    if not create_release_package():
        return False
    
    # 创建ZIP包
    if not create_zip_package():
        return False
    
    # 显示结果
    show_build_results()
    
    print(f"\n🎉 构建完成！")
    print(f"📁 发布文件位于: {RELEASE_DIR}")
    print(f"📦 ZIP包位于项目根目录")
    print("现在您可以将ZIP包分发给用户使用。")
    
    return True

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️  用户中断了构建过程")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 构建过程中发生错误: {e}")
        sys.exit(1)
