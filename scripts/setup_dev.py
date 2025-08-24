#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
开发环境设置脚本

自动设置开发环境，安装依赖，配置工具
"""

import os
import sys
import subprocess
import venv
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
VENV_DIR = PROJECT_ROOT / "venv"

def create_virtual_environment():
    """创建虚拟环境"""
    print("🐍 创建Python虚拟环境...")
    
    if VENV_DIR.exists():
        print(f"   ⚠️  虚拟环境已存在: {VENV_DIR}")
        return True
    
    try:
        venv.create(VENV_DIR, with_pip=True)
        print(f"   ✅ 虚拟环境已创建: {VENV_DIR}")
        return True
    except Exception as e:
        print(f"   ❌ 创建虚拟环境失败: {e}")
        return False

def get_pip_executable():
    """获取pip可执行文件路径"""
    if os.name == 'nt':  # Windows
        return VENV_DIR / "Scripts" / "pip.exe"
    else:  # Unix/Linux/Mac
        return VENV_DIR / "bin" / "pip"

def get_python_executable():
    """获取Python可执行文件路径"""
    if os.name == 'nt':  # Windows
        return VENV_DIR / "Scripts" / "python.exe"
    else:  # Unix/Linux/Mac
        return VENV_DIR / "bin" / "python"

def install_dependencies():
    """安装依赖项"""
    print("📦 安装项目依赖...")
    
    pip_exe = get_pip_executable()
    if not pip_exe.exists():
        print(f"   ❌ 找不到pip: {pip_exe}")
        return False
    
    # 升级pip
    try:
        subprocess.run([str(pip_exe), "install", "--upgrade", "pip"], 
                      check=True, capture_output=True)
        print("   ✅ pip已升级")
    except subprocess.CalledProcessError as e:
        print(f"   ⚠️  pip升级失败: {e}")
    
    # 安装开发依赖
    requirements_dev = PROJECT_ROOT / "requirements-dev.txt"
    if requirements_dev.exists():
        try:
            subprocess.run([str(pip_exe), "install", "-r", str(requirements_dev)], 
                          check=True, capture_output=True)
            print("   ✅ 开发依赖已安装")
            return True
        except subprocess.CalledProcessError as e:
            print(f"   ❌ 安装开发依赖失败: {e}")
            return False
    else:
        print(f"   ❌ 找不到requirements-dev.txt")
        return False

def setup_git_hooks():
    """设置Git钩子"""
    print("🔧 设置Git钩子...")
    
    git_dir = PROJECT_ROOT / ".git"
    if not git_dir.exists():
        print("   ⚠️  不是Git仓库，跳过Git钩子设置")
        return True
    
    hooks_dir = git_dir / "hooks"
    hooks_dir.mkdir(exist_ok=True)
    
    # 创建pre-commit钩子
    pre_commit_hook = hooks_dir / "pre-commit"
    pre_commit_content = f"""#!/bin/sh
# Pre-commit hook for AI Code Context Analyzer

echo "🔍 Running pre-commit checks..."

# 激活虚拟环境
if [ -f "{VENV_DIR}/bin/activate" ]; then
    source {VENV_DIR}/bin/activate
elif [ -f "{VENV_DIR}/Scripts/activate" ]; then
    source {VENV_DIR}/Scripts/activate
fi

# 运行代码格式化检查
echo "📝 Checking code formatting..."
black --check app/ main.py
if [ $? -ne 0 ]; then
    echo "❌ Code formatting check failed. Run 'black app/ main.py' to fix."
    exit 1
fi

# 运行代码检查
echo "🔍 Running flake8..."
flake8 app/ main.py
if [ $? -ne 0 ]; then
    echo "❌ Code quality check failed."
    exit 1
fi

# 运行类型检查
echo "🔍 Running mypy..."
mypy app/
if [ $? -ne 0 ]; then
    echo "❌ Type check failed."
    exit 1
fi

echo "✅ All pre-commit checks passed!"
"""
    
    try:
        with open(pre_commit_hook, 'w', encoding='utf-8') as f:
            f.write(pre_commit_content)
        
        # 设置执行权限
        if os.name != 'nt':  # 非Windows系统
            os.chmod(pre_commit_hook, 0o755)
        
        print("   ✅ Pre-commit钩子已设置")
        return True
    except Exception as e:
        print(f"   ❌ 设置Git钩子失败: {e}")
        return False

def create_vscode_config():
    """创建VS Code配置"""
    print("⚙️  创建VS Code配置...")
    
    vscode_dir = PROJECT_ROOT / ".vscode"
    vscode_dir.mkdir(exist_ok=True)
    
    # settings.json
    settings = {
        "python.defaultInterpreterPath": str(get_python_executable()),
        "python.formatting.provider": "black",
        "python.linting.enabled": True,
        "python.linting.flake8Enabled": True,
        "python.linting.mypyEnabled": True,
        "python.testing.pytestEnabled": True,
        "python.testing.pytestArgs": ["."],
        "files.exclude": {
            "**/__pycache__": True,
            "**/*.pyc": True,
            "**/build": True,
            "**/dist": True
        },
        "editor.formatOnSave": True,
        "editor.codeActionsOnSave": {
            "source.organizeImports": True
        }
    }
    
    settings_file = vscode_dir / "settings.json"
    try:
        import json
        with open(settings_file, 'w', encoding='utf-8') as f:
            json.dump(settings, f, indent=4)
        print(f"   ✅ VS Code设置已创建: {settings_file}")
    except Exception as e:
        print(f"   ❌ 创建VS Code设置失败: {e}")
    
    # launch.json
    launch_config = {
        "version": "0.2.0",
        "configurations": [
            {
                "name": "Python: 启动应用",
                "type": "python",
                "request": "launch",
                "program": str(PROJECT_ROOT / "main.py"),
                "console": "integratedTerminal",
                "cwd": str(PROJECT_ROOT)
            },
            {
                "name": "Python: 运行测试",
                "type": "python",
                "request": "launch",
                "module": "pytest",
                "args": ["-v"],
                "console": "integratedTerminal",
                "cwd": str(PROJECT_ROOT)
            }
        ]
    }
    
    launch_file = vscode_dir / "launch.json"
    try:
        with open(launch_file, 'w', encoding='utf-8') as f:
            json.dump(launch_config, f, indent=4)
        print(f"   ✅ VS Code调试配置已创建: {launch_file}")
    except Exception as e:
        print(f"   ❌ 创建VS Code调试配置失败: {e}")

def run_initial_tests():
    """运行初始测试"""
    print("🧪 运行初始测试...")
    
    python_exe = get_python_executable()
    if not python_exe.exists():
        print(f"   ❌ 找不到Python: {python_exe}")
        return False
    
    try:
        # 尝试导入主要模块
        result = subprocess.run([str(python_exe), "-c", "import app; print('✅ 模块导入成功')"], 
                              cwd=PROJECT_ROOT, 
                              capture_output=True, text=True)
        
        if result.returncode == 0:
            print("   ✅ 模块导入测试通过")
        else:
            print(f"   ❌ 模块导入失败: {result.stderr}")
            return False
        
        # 运行pytest（如果存在测试）
        test_dir = PROJECT_ROOT / "tests"
        if test_dir.exists():
            result = subprocess.run([str(python_exe), "-m", "pytest", "--version"], 
                                  capture_output=True, text=True)
            if result.returncode == 0:
                result = subprocess.run([str(python_exe), "-m", "pytest", "-v"], 
                                      cwd=PROJECT_ROOT, 
                                      capture_output=True, text=True)
                if result.returncode == 0:
                    print("   ✅ 所有测试通过")
                else:
                    print(f"   ⚠️  部分测试失败: {result.stdout}")
        
        return True
        
    except Exception as e:
        print(f"   ❌ 测试运行失败: {e}")
        return False

def show_next_steps():
    """显示后续步骤"""
    print("\n" + "="*50)
    print("🎉 开发环境设置完成！")
    print("="*50)
    
    print("\n📋 后续步骤:")
    
    if os.name == 'nt':  # Windows
        activate_cmd = f"{VENV_DIR}\\Scripts\\activate"
    else:  # Unix/Linux/Mac
        activate_cmd = f"source {VENV_DIR}/bin/activate"
    
    print(f"1. 激活虚拟环境:")
    print(f"   {activate_cmd}")
    
    print(f"\n2. 运行应用:")
    print(f"   python main.py")
    
    print(f"\n3. 运行测试:")
    print(f"   pytest")
    
    print(f"\n4. 代码格式化:")
    print(f"   black app/ main.py")
    
    print(f"\n5. 代码检查:")
    print(f"   flake8 app/ main.py")
    
    print(f"\n6. 类型检查:")
    print(f"   mypy app/")
    
    print(f"\n📁 项目目录: {PROJECT_ROOT}")
    print(f"🐍 虚拟环境: {VENV_DIR}")
    
    print(f"\n💡 提示:")
    print(f"   - 使用VS Code打开项目获得最佳开发体验")
    print(f"   - Git钩子已设置，提交前会自动检查代码质量")
    print(f"   - 查看CONTRIBUTING.md了解贡献指南")

def main():
    """主函数"""
    print("🚀 AI代码上下文分析工具 - 开发环境设置")
    print("="*50)
    
    steps = [
        ("创建虚拟环境", create_virtual_environment),
        ("安装依赖项", install_dependencies),
        ("设置Git钩子", setup_git_hooks),
        ("创建VS Code配置", create_vscode_config),
        ("运行初始测试", run_initial_tests),
    ]
    
    for name, step_func in steps:
        print(f"\n{name}...")
        if not step_func():
            print(f"❌ {name}失败")
            return False
        print()
    
    show_next_steps()
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
