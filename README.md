# AI代码上下文分析工具

**一个智能的代码上下文分析工具，专为AI模型优化**

<div align="center">

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![PySide6](https://img.shields.io/badge/GUI-PySide6-green.svg)](https://doc.qt.io/qtforpython/)
[![Tree-sitter](https://img.shields.io/badge/Parser-Tree--sitter-orange.svg)](https://tree-sitter.github.io/tree-sitter/)

[功能特点](#-功能特点) • [安装指南](#-安装指南) • [使用说明](#-使用说明) • [支持语言](#-支持的编程语言) • [贡献指南](#-贡献指南)

</div>

---

## 📖 项目简介

AI Code Context Analyzer 是一个现代化的代码分析工具，旨在为AI模型提供高质量的代码上下文。它能够智能地分析代码结构、提取关键符号信息，并生成适合AI理解的结构化文档。

### 🎯 设计目标

- **AI优先**: 专门为AI模型的代码理解需求设计
- **智能过滤**: 自动排除构建文件、依赖包等无关内容
- **多语言支持**: 基于Tree-sitter的强大语法分析能力
- **用户友好**: 直观的图形界面，简单易用
- **高性能**: 多线程并行处理，快速分析大型项目

## ✨ 功能特点

### 🔍 智能代码分析
- **多语言支持**: 支持30+种主流编程语言
- **深度解析**: 提取函数、类、变量、导入等代码符号
- **语法树分析**: 基于Tree-sitter的精确语法分析
- **ANTLR增强**: 可选的ANTLR深度分析支持

### 📁 智能文件选择
- **交互式文件树**: 带复选框的层级文件选择
- **智能过滤**: 自动排除`node_modules`、`__pycache__`等无关目录
- **批量操作**: 全选、反选、智能全选等便捷操作
- **状态持久化**: 自动保存和恢复文件选择状态

### 📊 丰富的导出格式
- **LLM优化格式**: 专为大语言模型优化的文本格式
- **Markdown**: 结构化的Markdown文档
- **JSON**: 机器可读的结构化数据
- **HTML**: 带样式的网页格式
- **PDF**: 专业的文档格式

### 🎨 现代化界面
- **系统原生样式**: 完美融入操作系统界面
- **响应式设计**: 自适应窗口大小
- **实时反馈**: 详细的进度显示和状态信息
- **快捷键支持**: 提高操作效率

### ⚙️ 高度可配置
- **过滤规则**: 可自定义文件和目录过滤规则
- **分析选项**: 灵活的分析深度和范围配置
- **导出设置**: 可定制的输出格式和内容
- **主题支持**: 支持浅色和深色主题

## 🚀 安装指南

### 方式一：下载可执行文件 (推荐)

1. 访问 [Releases 页面](https://github.com/anyme123/ai-code-context-analyzer/releases)
2. 下载最新版本的 ZIP 文件
3. 解压到任意目录
4. 双击运行 `AI代码上下文分析工具.exe`

**系统要求**:
- Windows 10/11 (64位)
- 4GB RAM (推荐)
- 100MB 可用磁盘空间

### 方式二：从源码安装

```bash
# 克隆仓库
git clone https://github.com/anyme123/ai-code-context-analyzer.git
cd ai-code-context-analyzer

# 安装依赖
pip install -r requirements.txt

# 运行程序
python main.py
```

**系统要求**:
- Python 3.9+
- pip 包管理器

### 方式三：开发环境安装

```bash
# 克隆仓库
git clone https://github.com/anyme123/ai-code-context-analyzer.git
cd ai-code-context-analyzer

# 安装开发依赖
pip install -r requirements-dev.txt

# 运行测试
pytest

# 运行程序
python main.py
```

## 📚 使用说明

### 基本使用流程

1. **启动程序**
   ```bash
   python main.py  # 或双击可执行文件
   ```

2. **选择项目**
   - 点击 "选择项目文件夹" 按钮
   - 选择要分析的代码项目根目录

3. **选择文件**
   - 使用文件树选择要分析的文件
   - 点击 "智能全选" 自动选择代码文件
   - 或手动勾选特定文件和目录

4. **配置分析**
   - 选择是否启用ANTLR深度分析
   - 通过 "工具" → "智能过滤配置" 自定义过滤规则

5. **开始分析**
   - 点击 "开始分析" 按钮
   - 等待分析完成，查看进度和状态

6. **导出结果**
   - 点击 "导出结果" 按钮
   - 选择导出格式和保存位置

### 高级功能

#### 智能文件过滤
程序会自动排除以下类型的文件：
- 构建产物: `*.pyc`, `*.class`, `*.o`, `*.exe`
- 依赖目录: `node_modules/`, `__pycache__/`, `.git/`
- 配置文件: `package-lock.json`, `.env`, `.gitignore`
- 媒体文件: `*.png`, `*.jpg`, `*.mp4`, `*.pdf`

#### 文件树操作
- **智能全选**: 只选择代码相关文件
- **全选/全不选**: 选择或取消选择所有文件
- **反选**: 反转当前选择状态
- **全部展开/折叠**: 控制文件树的展开状态
- **智能展开**: 只展开包含选中文件的目录

#### 快捷键
- `F5`: 开始分析
- `Ctrl+E`: 导出结果
- `Ctrl+Shift+E`: 展开所有目录
- `Ctrl+Shift+C`: 折叠所有目录
- `Ctrl+Alt+E`: 智能展开

## 🌐 支持的编程语言

| 语言 | 扩展名 | 支持程度 | 特殊功能 |
|------|--------|----------|----------|
| **Python** | `.py` | ✅ 完整支持 | 类、函数、装饰器、导入 |
| **JavaScript** | `.js`, `.mjs` | ✅ 完整支持 | 函数、类、模块、ES6+ |
| **TypeScript** | `.ts`, `.tsx` | ✅ 完整支持 | 类型定义、接口、泛型 |
| **Java** | `.java` | ✅ 完整支持 | 类、方法、包、注解 |
| **C/C++** | `.c`, `.cpp`, `.h`, `.hpp` | ✅ 完整支持 | 函数、结构体、宏 |
| **Go** | `.go` | ✅ 完整支持 | 函数、结构体、接口 |
| **Rust** | `.rs` | ✅ 完整支持 | 函数、结构体、trait |
| **C#** | `.cs` | ✅ 完整支持 | 类、方法、属性 |
| **PHP** | `.php` | ✅ 完整支持 | 类、函数、命名空间 |
| **Ruby** | `.rb` | ✅ 完整支持 | 类、方法、模块 |
| **Swift** | `.swift` | ✅ 完整支持 | 类、函数、协议 |
| **Kotlin** | `.kt` | ✅ 完整支持 | 类、函数、扩展 |
| **HTML** | `.html`, `.htm` | ✅ 完整支持 | 标签、属性 |
| **CSS** | `.css`, `.scss`, `.sass` | ✅ 完整支持 | 选择器、规则 |
| **SQL** | `.sql` | ✅ 完整支持 | 表、函数、存储过程 |
| **Shell** | `.sh`, `.bash` | ✅ 完整支持 | 函数、变量 |
| **YAML** | `.yml`, `.yaml` | ✅ 完整支持 | 配置结构 |
| **JSON** | `.json` | ✅ 完整支持 | 数据结构 |
| **XML** | `.xml` | ✅ 完整支持 | 标签、属性 |

> 💡 **提示**: 更多语言支持正在持续添加中。如果您需要特定语言支持，请提交 [Issue](https://github.com/anyme123/ai-code-context-analyzer/issues)。

### 基本工作流程

1. **选择项目**: 点击"选择项目文件夹"选择要分析的代码项目
2. **开始分析**: 点击"开始分析"按钮，等待分析完成
3. **查看结果**: 在"分析结果"标签页查看统计信息和符号分布
4. **导出数据**: 在"导出设置"标签页选择格式并导出结果

### 支持的编程语言

| 语言类别 | 支持的语言 |
|---------|-----------|
| **系统编程** | C, C++, Rust, Go, Zig |
| **应用开发** | Python, Java, C#, Kotlin, Swift |
| **Web前端** | JavaScript, TypeScript, HTML, CSS, SCSS |
| **Web框架** | Vue, Svelte, React (JSX), Angular |
| **脚本语言** | Python, Ruby, PHP, Perl, Lua |
| **函数式** | Haskell, OCaml, F#, Clojure, Elixir |
| **数据科学** | R, Julia, MATLAB |
| **配置文件** | YAML, JSON, XML, TOML |
| **数据库** | SQL, GraphQL |
| **其他** | Bash, PowerShell, Dockerfile, Makefile |

### 导出格式说明

#### LLM文本格式 (llmtxt)
- **用途**: LLM训练和上下文分析
- **特点**: 人类可读的结构化文本
- **包含**: 项目结构、符号摘要、导入关系、完整源代码

#### Markdown文档格式 (markdown)
- **用途**: 项目文档、代码审查、质量报告
- **特点**: 美观的可视化格式，包含表格和统计图表
- **包含**: 项目统计、代码质量分析、符号分类、ANTLR深度分析结果

#### 仓库映射格式 (repo_map)
- **用途**: 代码库结构分析和可视化
- **特点**: JSON格式，便于程序处理
- **包含**: 文件元数据、符号信息、依赖关系

#### YAML格式
- **用途**: 配置和数据交换
- **特点**: 结构化数据，支持嵌套
- **包含**: 项目统计、文件分析结果

## ⚙️ 配置

### 全局配置 (config.yaml)

```yaml
application:
  language: "zh_CN"  # zh_CN, en_US

performance:
  max_file_size: "10MB"
  max_total_size: "100MB"
  worker_threads: 4

parsing:
  ignore_patterns:
    directories: ["node_modules", "__pycache__", ".git"]
    files: ["*.log", "*.tmp", "*.cache"]
  include_extensions: ["py", "js", "ts", "java", "cpp"]

export:
  default_format: "llmtxt"
  output_directory: "./exports"
  include_file_tree: true
```

### 项目特定配置 (.codeanalyzer.yaml)

在项目根目录创建 `.codeanalyzer.yaml` 文件：

```yaml
project:
  name: "MyProject"
  description: "项目描述"

custom_ignore:
  directories: ["vendor", "third_party"]
  files: ["*.generated.*"]

export_templates:
  custom_llm:
    format: "llmtxt"
    include_comments: true
    include_tests: false
```

## 🏗️ 项目架构

```
ai-code-analyzer/
├── main.py                 # 应用程序入口
├── setup.py               # 安装脚本
├── test_core.py           # 核心功能测试
├── config.yaml            # 全局配置
├── requirements.txt       # 依赖包列表
├── app/                   # 应用程序代码
│   ├── core/              # 核心业务逻辑
│   │   ├── analyzer.py    # 代码解析引擎
│   │   ├── exporter.py    # 导出系统
│   │   ├── file_manager.py # 文件管理
│   │   └── config.py      # 配置管理
│   ├── ui/                # 用户界面
│   │   ├── main_window.py # 主窗口
│   │   ├── components/    # UI组件
│   │   └── dialogs/       # 对话框
│   ├── utils/             # 工具函数
│   │   ├── logger.py      # 日志系统
│   │   └── file_utils.py  # 文件工具
│   └── resources/         # 资源文件
│       ├── icons/         # 图标
│       ├── templates/     # 模板
│       └── locales/       # 国际化
└── exports/               # 导出文件目录
```

## 🧪 测试

运行核心功能测试：

```bash
python test_core.py
```

测试包括：
- 配置管理器测试
- 文件管理器测试  
- 代码分析器测试
- 导出系统测试

## 🔧 开发

### 开发环境设置

```bash
# 安装开发依赖
pip install pytest pytest-qt black flake8 mypy

# 代码格式化
black app/ test_core.py main.py

# 代码检查
flake8 app/

# 类型检查
mypy app/
```

### 添加新语言支持

1. 确认Tree-sitter-language-pack支持该语言
2. 在 `analyzer.py` 中添加扩展名映射
3. 在 `SYMBOL_TYPE_MAPPING` 中添加符号类型映射
4. 测试解析功能

### 添加新导出格式

1. 在 `exporter.py` 中添加新的导出方法
2. 在主界面中添加格式选项
3. 更新配置文件模板
4. 编写测试用例

## 🤝 贡献指南

我们欢迎所有形式的贡献！

### 如何贡献

1. **Fork 项目**
2. **创建功能分支** (`git checkout -b feature/AmazingFeature`)
3. **提交更改** (`git commit -m 'Add some AmazingFeature'`)
4. **推送到分支** (`git push origin feature/AmazingFeature`)
5. **创建 Pull Request**

### 贡献类型

- 🐛 **Bug 修复**
- ✨ **新功能**
- 📚 **文档改进**
- 🎨 **UI/UX 改进**
- 🌐 **新语言支持**
- ⚡ **性能优化**

### 代码规范

- 使用 **Black** 进行代码格式化
- 使用 **flake8** 进行代码检查
- 使用 **mypy** 进行类型检查
- 编写单元测试覆盖新功能

## 📄 许可证

本项目采用 [MIT 许可证](LICENSE) - 查看 LICENSE 文件了解详情。

## 🙏 致谢

- [Tree-sitter](https://tree-sitter.github.io/) - 强大的语法分析库
- [ANTLR](https://www.antlr.org/) - 语言识别工具
- [PySide6](https://doc.qt.io/qtforpython/) - Python Qt 绑定
- 所有贡献者和用户的支持

## 📞 联系我们

- **GitHub Issues**: [提交问题](https://github.com/anyme123/ai-code-context-analyzer/issues)
- **GitHub Discussions**: [参与讨论](https://github.com/anyme123/ai-code-context-analyzer/discussions)
- **Email**: your-email@example.com

## 🔗 相关链接

- [更新日志](CHANGELOG.md)
- [贡献指南](CONTRIBUTING.md)
- [许可证](LICENSE)

---

<div align="center">

**如果这个项目对您有帮助，请给我们一个 ⭐ Star！**

Made with ❤️ by [anyme123](https://github.com/anyme123)

</div>

## 📝 许可证

MIT License - 详见 [LICENSE](LICENSE) 文件

## 🤝 贡献

欢迎提交Issue和Pull Request！

### 贡献指南

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开 Pull Request

## 📞 支持

- 📧 邮箱: support@codeanalyzer.local
- 🐛 问题反馈: [GitHub Issues](https://github.com/anyme123/ai-code-context-analyzer/issues)
- 📖 文档: [使用说明 (README)](https://github.com/anyme123/ai-code-context-analyzer#-使用说明)

## 🙏 致谢

- [Tree-sitter](https://tree-sitter.github.io/) - 强大的解析器生成工具
- [ANTLR4](https://www.antlr.org/) - 深度语义分析和代码质量评估
- [PySide6](https://doc.qt.io/qtforpython/) - Python Qt绑定
- [tree-sitter-language-pack](https://github.com/grantjenks/py-tree-sitter-language-pack) - 预构建语言包

---

⭐ 如果这个项目对你有帮助，请给个Star！
