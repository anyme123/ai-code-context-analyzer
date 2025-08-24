# 贡献指南

感谢您对AI代码上下文分析工具的关注！我们欢迎所有形式的贡献，包括但不限于代码、文档、测试、反馈和建议。

## 🤝 如何贡献

### 报告问题

如果您发现了bug或有功能建议，请：

1. 检查 [Issues](https://github.com/anyme123/ai-code-context-analyzer/issues) 确认问题未被报告
2. 使用相应的Issue模板创建新Issue
3. 提供详细的问题描述和复现步骤
4. 如果可能，请提供错误日志和环境信息

### 提交代码

1. **Fork 仓库**
   ```bash
   # 在GitHub上Fork仓库，然后克隆到本地
   git clone https://github.com/YOUR_USERNAME/ai-code-context-analyzer.git
   cd ai-code-context-analyzer
   ```

2. **创建功能分支**
   ```bash
   git checkout -b feature/your-feature-name
   # 或
   git checkout -b fix/your-bug-fix
   ```

3. **设置开发环境**
   ```bash
   # 创建虚拟环境
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   # 或
   venv\Scripts\activate     # Windows
   
   # 安装开发依赖
   pip install -r requirements-dev.txt
   ```

4. **进行开发**
   - 编写代码
   - 添加测试
   - 更新文档

5. **运行测试**
   ```bash
   # 运行所有测试
   pytest
   
   # 运行代码格式化
   black app/ main.py
   
   # 运行代码检查
   flake8 app/
   
   # 运行类型检查
   mypy app/
   ```

6. **提交更改**
   ```bash
   git add .
   git commit -m "feat: add your feature description"
   ```

7. **推送并创建PR**
   ```bash
   git push origin feature/your-feature-name
   ```
   然后在GitHub上创建Pull Request

## 📝 代码规范

### 代码风格

- 使用 **Black** 进行代码格式化
- 遵循 **PEP 8** Python代码规范
- 使用 **flake8** 进行代码检查
- 使用 **mypy** 进行类型检查

### 提交信息规范

使用 [Conventional Commits](https://www.conventionalcommits.org/) 格式：

```
<type>[optional scope]: <description>

[optional body]

[optional footer(s)]
```

**类型 (type)**:
- `feat`: 新功能
- `fix`: 修复bug
- `docs`: 文档更新
- `style`: 代码格式化（不影响功能）
- `refactor`: 代码重构
- `test`: 添加或修改测试
- `chore`: 构建过程或辅助工具的变动

**示例**:
```
feat(ui): add file tree expand/collapse functionality
fix(analyzer): handle empty files correctly
docs(readme): update installation instructions
```

### 代码结构

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
模块文档字符串

描述模块的功能和用途
"""

from typing import List, Dict, Optional
import logging

# 导入顺序：标准库 -> 第三方库 -> 本地模块


class ExampleClass:
    """类文档字符串"""
    
    def __init__(self, param: str) -> None:
        """初始化方法"""
        self.param = param
    
    def example_method(self, arg: int) -> bool:
        """
        方法文档字符串
        
        Args:
            arg: 参数描述
            
        Returns:
            返回值描述
            
        Raises:
            ValueError: 异常描述
        """
        pass
```

## 🧪 测试指南

### 运行测试

```bash
# 运行所有测试
pytest

# 运行特定测试文件
pytest tests/test_analyzer.py

# 运行带覆盖率的测试
pytest --cov=app --cov-report=html

# 运行GUI测试
pytest tests/test_ui.py -v
```

### 编写测试

- 为新功能编写单元测试
- 使用 `pytest` 框架
- GUI测试使用 `pytest-qt`
- 测试文件命名：`test_*.py`
- 测试函数命名：`test_*`

```python
import pytest
from app.core.analyzer import CodeAnalyzer


class TestCodeAnalyzer:
    """代码分析器测试"""
    
    def test_analyze_python_file(self):
        """测试Python文件分析"""
        analyzer = CodeAnalyzer()
        result = analyzer.analyze_file("test.py")
        assert result is not None
        assert "functions" in result
```

## 📚 文档贡献

### 文档类型

- **README.md**: 项目主要文档
- **CHANGELOG.md**: 版本更新日志
- **CONTRIBUTING.md**: 贡献指南（本文档）
- **代码注释**: 函数和类的文档字符串
- **Wiki**: GitHub Wiki页面

### 文档规范

- 使用Markdown格式
- 中英文混排时注意空格
- 使用清晰的标题层级
- 添加代码示例和截图
- 保持文档与代码同步更新

## 🌐 国际化

### 添加新语言支持

1. 在 `app/resources/locales/` 目录下创建语言文件
2. 翻译所有UI字符串
3. 在配置文件中注册新语言
4. 测试语言切换功能

### 翻译指南

- 保持术语一致性
- 考虑文化差异
- 测试UI布局适应性
- 更新文档的多语言版本

## 🔧 开发环境

### 推荐工具

- **IDE**: VS Code, PyCharm
- **Git客户端**: Git命令行, GitHub Desktop
- **Python版本**: 3.9+
- **虚拟环境**: venv, conda

### VS Code配置

推荐的 `.vscode/settings.json`:

```json
{
    "python.defaultInterpreterPath": "./venv/bin/python",
    "python.formatting.provider": "black",
    "python.linting.enabled": true,
    "python.linting.flake8Enabled": true,
    "python.linting.mypyEnabled": true,
    "files.exclude": {
        "**/__pycache__": true,
        "**/*.pyc": true
    }
}
```

## 📋 发布流程

### 版本发布

1. 更新版本号（`pyproject.toml`）
2. 更新 `CHANGELOG.md`
3. 创建Git标签
4. 构建发布包
5. 发布到GitHub Releases

### 发布检查清单

- [ ] 所有测试通过
- [ ] 文档已更新
- [ ] 版本号已更新
- [ ] CHANGELOG已更新
- [ ] 可执行文件构建成功
- [ ] 发布说明已准备

## 🎯 项目路线图

### 短期目标 (1-3个月)
- [ ] 添加更多编程语言支持
- [ ] 改进错误处理和用户反馈
- [ ] 优化大型项目的性能
- [ ] 添加更多导出格式

### 中期目标 (3-6个月)
- [ ] 实现插件系统
- [ ] 添加代码质量评估
- [ ] 支持命令行界面
- [ ] 添加配置导入/导出

### 长期目标 (6个月+)
- [ ] 云端分析支持
- [ ] AI辅助代码理解
- [ ] 集成开发环境插件
- [ ] 企业级功能

## 💬 社区

- **GitHub Issues**: 报告问题和功能请求
- **GitHub Discussions**: 讨论和交流
- **Email**: your-email@example.com

## 📄 许可证

通过贡献代码，您同意您的贡献将在 [MIT许可证](LICENSE) 下发布。

---

再次感谢您的贡献！每一个贡献都让这个项目变得更好。
