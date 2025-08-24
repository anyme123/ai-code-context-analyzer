#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
发布准备脚本

检查项目是否准备好发布，并生成发布说明
"""

import os
import sys
import subprocess
import re
from pathlib import Path
from datetime import datetime

PROJECT_ROOT = Path(__file__).parent.parent

def check_version_consistency():
    """检查版本号一致性"""
    print("🔍 检查版本号一致性...")
    
    # 从pyproject.toml读取版本
    pyproject_file = PROJECT_ROOT / "pyproject.toml"
    pyproject_version = None
    if pyproject_file.exists():
        with open(pyproject_file, 'r', encoding='utf-8') as f:
            content = f.read()
            match = re.search(r'version\s*=\s*"([^"]+)"', content)
            if match:
                pyproject_version = match.group(1)
    
    # 从main.py读取版本（如果有）
    main_file = PROJECT_ROOT / "main.py"
    main_version = None
    if main_file.exists():
        with open(main_file, 'r', encoding='utf-8') as f:
            content = f.read()
            match = re.search(r'__version__\s*=\s*["\']([^"\']+)["\']', content)
            if match:
                main_version = match.group(1)
    
    print(f"   pyproject.toml: {pyproject_version}")
    print(f"   main.py: {main_version or '未找到'}")
    
    if pyproject_version and main_version and pyproject_version != main_version:
        print("   ❌ 版本号不一致!")
        return False
    
    print("   ✅ 版本号一致")
    return pyproject_version

def check_changelog():
    """检查更新日志"""
    print("📝 检查更新日志...")
    
    changelog_file = PROJECT_ROOT / "CHANGELOG.md"
    if not changelog_file.exists():
        print("   ❌ 未找到CHANGELOG.md")
        return False
    
    with open(changelog_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 检查是否有未发布的内容
    if "[未发布]" in content:
        print("   ⚠️  CHANGELOG中有未发布的内容")
        return False
    
    # 检查最新版本
    version_pattern = r'\[(\d+\.\d+\.\d+)\]'
    matches = re.findall(version_pattern, content)
    if matches:
        latest_version = matches[0]
        print(f"   ✅ 最新版本: {latest_version}")
        return latest_version
    
    print("   ❌ 未找到版本信息")
    return False

def run_tests():
    """运行测试"""
    print("🧪 运行测试...")
    
    try:
        # 检查是否有pytest
        result = subprocess.run(["pytest", "--version"], 
                              capture_output=True, text=True)
        if result.returncode != 0:
            print("   ⚠️  pytest未安装，跳过测试")
            return True
        
        # 运行测试
        result = subprocess.run(["pytest", "-v"], 
                              cwd=PROJECT_ROOT, 
                              capture_output=True, text=True)
        
        if result.returncode == 0:
            print("   ✅ 所有测试通过")
            return True
        else:
            print("   ❌ 测试失败")
            print(result.stdout)
            print(result.stderr)
            return False
            
    except FileNotFoundError:
        print("   ⚠️  pytest未找到，跳过测试")
        return True

def check_code_quality():
    """检查代码质量"""
    print("🔍 检查代码质量...")
    
    checks = [
        ("black", ["black", "--check", "app/", "main.py"], "代码格式化"),
        ("flake8", ["flake8", "app/", "main.py"], "代码检查"),
        ("mypy", ["mypy", "app/"], "类型检查"),
    ]
    
    all_passed = True
    for tool, cmd, desc in checks:
        try:
            result = subprocess.run(cmd, cwd=PROJECT_ROOT, 
                                  capture_output=True, text=True)
            if result.returncode == 0:
                print(f"   ✅ {desc} ({tool})")
            else:
                print(f"   ❌ {desc} ({tool}) 失败")
                all_passed = False
        except FileNotFoundError:
            print(f"   ⚠️  {tool} 未安装，跳过 {desc}")
    
    return all_passed

def check_dependencies():
    """检查依赖项"""
    print("📦 检查依赖项...")
    
    requirements_file = PROJECT_ROOT / "requirements.txt"
    if not requirements_file.exists():
        print("   ❌ 未找到requirements.txt")
        return False
    
    try:
        # 检查是否所有依赖都能安装
        result = subprocess.run(["pip", "check"], 
                              capture_output=True, text=True)
        if result.returncode == 0:
            print("   ✅ 依赖项检查通过")
            return True
        else:
            print("   ❌ 依赖项有冲突")
            print(result.stdout)
            return False
    except FileNotFoundError:
        print("   ⚠️  pip未找到")
        return False

def generate_release_notes(version):
    """生成发布说明"""
    print("📄 生成发布说明...")
    
    changelog_file = PROJECT_ROOT / "CHANGELOG.md"
    if not changelog_file.exists():
        return None
    
    with open(changelog_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 提取当前版本的更新内容
    version_pattern = rf'\[{re.escape(version)}\].*?\n(.*?)(?=\n## \[|\n---|\Z)'
    match = re.search(version_pattern, content, re.DOTALL)
    
    if match:
        release_notes = match.group(1).strip()
        
        # 生成发布说明文件
        release_notes_file = PROJECT_ROOT / f"release_notes_v{version}.md"
        with open(release_notes_file, 'w', encoding='utf-8') as f:
            f.write(f"# AI代码上下文分析工具 v{version}\n\n")
            f.write(f"发布日期: {datetime.now().strftime('%Y-%m-%d')}\n\n")
            f.write(release_notes)
            f.write("\n\n## 下载\n\n")
            f.write("- [Windows可执行文件](https://github.com/anyme123/ai-code-context-analyzer/releases/latest)\n")
            f.write("- [源代码](https://github.com/anyme123/ai-code-context-analyzer/archive/refs/tags/v{version}.zip)\n")
        
        print(f"   ✅ 发布说明已生成: {release_notes_file}")
        return release_notes_file
    
    print("   ❌ 无法提取发布说明")
    return None

def check_git_status():
    """检查Git状态"""
    print("📋 检查Git状态...")
    
    try:
        # 检查是否有未提交的更改
        result = subprocess.run(["git", "status", "--porcelain"], 
                              cwd=PROJECT_ROOT, 
                              capture_output=True, text=True)
        
        if result.stdout.strip():
            print("   ⚠️  有未提交的更改:")
            print(result.stdout)
            return False
        
        # 检查当前分支
        result = subprocess.run(["git", "branch", "--show-current"], 
                              cwd=PROJECT_ROOT, 
                              capture_output=True, text=True)
        
        current_branch = result.stdout.strip()
        print(f"   ✅ 当前分支: {current_branch}")
        
        if current_branch != "main":
            print("   ⚠️  不在main分支上")
            return False
        
        return True
        
    except FileNotFoundError:
        print("   ⚠️  Git未找到")
        return False

def main():
    """主函数"""
    print("🚀 AI代码上下文分析工具 - 发布准备检查")
    print("="*50)
    
    checks = [
        ("版本号一致性", check_version_consistency),
        ("更新日志", check_changelog),
        ("Git状态", check_git_status),
        ("依赖项", check_dependencies),
        ("代码质量", check_code_quality),
        ("测试", run_tests),
    ]
    
    results = {}
    version = None
    
    for name, check_func in checks:
        result = check_func()
        results[name] = result
        if name == "版本号一致性" and result:
            version = result
        print()
    
    # 总结
    print("="*50)
    print("📊 检查结果总结")
    print("="*50)
    
    all_passed = True
    for name, result in results.items():
        status = "✅" if result else "❌"
        print(f"{status} {name}")
        if not result:
            all_passed = False
    
    if all_passed:
        print(f"\n🎉 所有检查通过！项目已准备好发布 v{version}")
        
        # 生成发布说明
        if version:
            release_notes_file = generate_release_notes(version)
            if release_notes_file:
                print(f"\n📄 发布说明已生成: {release_notes_file}")
        
        print(f"\n📋 下一步:")
        print(f"1. 创建Git标签: git tag v{version}")
        print(f"2. 推送标签: git push origin v{version}")
        print(f"3. 在GitHub上创建Release")
        print(f"4. 上传构建的可执行文件")
        
    else:
        print(f"\n⚠️  有检查未通过，请修复后再发布")
        return False
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
