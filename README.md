# 启真网课自动化软件 (Qizhen Auto-Learner)

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Platform: Windows](https://img.shields.io/badge/platform-Windows-lightgrey.svg)](https://www.microsoft.com/windows/)

一个智能的超星学习通网课自动化工具，支持视频自动播放、AI智能答题、弹窗自动检测等功能。

## 🚀 功能特性

### 核心功能
- **🎬 视频自动播放** - 智能监控视频状态，自动处理播放控制
- **🧠 AI智能答题** - 本地AI模型智能回答各类题目
- **👁️ 视觉弹窗检测** - 计算机视觉技术检测答题弹窗
- **📝 OCR文字识别** - 从截图中提取题目文字
- **📚 章节测验处理** - 自动完成整个章节测验
- **🔐 智能登录管理** - 支持Cookie保存、自动登录、手动登录 ⭐
- **🖥️ 图形用户界面** - 友好的GUI操作界面

### 技术特色
- **🔒 隐私保护** - 本地AI模型，数据不上传云端
- **🎯 智能识别** - 支持多种题型和弹窗检测
- **⚡ 高效稳定** - 多线程设计，错误恢复机制
- **🔧 易于扩展** - 模块化设计，便于二次开发
- **🎭 反检测策略** - 模拟人类行为，降低被检测风险

## 📋 系统要求

### 硬件要求
- **操作系统**: Windows 10/11 (64位)
- **内存**: 最少4GB，推荐8GB以上
- **存储**: 至少2GB可用空间
- **显卡**: 支持CUDA的NVIDIA显卡（可选，用于加速AI推理）

### 软件要求
- **Python**: 3.8 或更高版本
- **浏览器**: Chrome、Edge 或 Firefox 最新版本
- **Tesseract**: OCR引擎（安装指南见下文）

## 🛠️ 安装指南

### ⚡ 快速安装（推荐）

**一键安装所有依赖和配置：**

```bash
# 运行自动安装脚本
python setup.py
```

脚本会自动完成：
- ✅ 检查Python版本和依赖
- ✅ 安装所有Python包
- ✅ 创建必要目录
- ✅ 配置AI模型
- ✅ 创建启动脚本

**详细步骤请查看 [快速开始指南](QUICK_START.md)**

### 📦 手动安装

#### 1. 克隆项目

```bash
git clone <你的仓库地址>
cd qizhen-auto-learner
```

#### 2. 安装Python依赖

```bash
# 升级pip
python -m pip install --upgrade pip

# 安装依赖（推荐使用国内镜像加速）
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

#### 3. 安装Tesseract OCR

**Windows系统：**
1. 下载安装程序：[https://github.com/UB-Mannheim/tesseract/wiki](https://github.com/UB-Mannheim/tesseract/wiki)
2. 运行安装程序，建议安装到 `C:\Program Files\Tesseract-OCR`
3. 将安装路径添加到系统环境变量PATH
4. 下载中文语言包：https://github.com/tesseract-ocr/tessdata
   - 下载 `chi_sim.traineddata`
   - 放到 `C:\Program Files\Tesseract-OCR\tessdata\`

**验证安装：**
```bash
tesseract --version
```

#### 4. 下载AI模型（可选）

**方式1：使用下载脚本（推荐）**
```bash
# 下载轻量级模型（约1GB，推荐）
python download_model.py --model tiny --mirror

# 下载较大模型（约3.5GB，需能够访问 HuggingFace）
python download_model.py --model small --mirror

# 查看所有可用模型
python download_model.py --list
```

**方式2：首次运行时自动下载**
- 默认配置使用 `Qwen/Qwen2-0.5B-Instruct`，已在 `config/default_config.yaml` 指定
- 如果下载失败，或需要更大模型，请使用方式1手动下载

## 🚀 快速开始

### 启动程序

**方式1：使用启动脚本（推荐）**
```bash
# Windows: 双击 启动.bat
# 或命令行运行
python launch.py
```

**方式2：直接运行**
```bash
# 启动GUI界面
python src/main.py

# 命令行模式
python src/main.py --cli

# 运行演示模式
python src/main.py --cli --demo

# 运行测试模式
python src/main.py --cli --test

# 自动化指定页面（带登录）
python src/main.py --cli --url "URL" --username "手机号" --password "密码"
```

### 使用GUI界面

1. **登录账号** ⭐
   - 方式1（推荐）：不输入账号密码，点击"登录"，在浏览器中手动登录
   - 方式2：输入账号密码，点击"登录"自动登录
   - Cookie会自动保存，下次启动无需重新登录

2. **设置目标URL** - 在"控制面板"中输入学习通页面URL
3. **选择自动化模式** - 根据需要选择完全自动化、仅视频或仅答题模式
4. **开始自动化** - 点击"开始自动化"按钮
5. **监控状态** - 在"状态监控"页面查看实时状态
6. **查看日志** - 在"运行日志"页面查看详细日志

### 配置文件

配置文件位于 `config/default_config.yaml`，包含以下主要配置：

```yaml
# 浏览器配置
browser:
  type: "chrome"           # 浏览器类型
  debug_port: 9222         # 调试端口
  headless: false          # 是否无头模式

# AI模型配置
ai:
  model_name: "Qwen/Qwen2-0.5B-Instruct"  # 模型名称（轻量级，约1GB）
  device: "auto"           # 运行设备 (auto/cuda/cpu)
  use_quantization: true   # 是否使用量化

# 监控配置
monitoring:
  check_interval: 2.0      # 检查间隔(秒)
  video_poll_interval: 1.0 # 视频轮询间隔
```

## 🧪 测试

### 运行测试

```bash
# 运行所有测试
python -m pytest tests/

# 运行特定测试
python tests/test_browser_connector.py
```

### 功能测试

```bash
# 启动演示模式
python src/main.py --cli --demo

# 启动测试模式
python src/main.py --cli --test
```

## 📁 项目结构

```
qizhen-auto-learner/
├── src/                    # 源代码
│   ├── main.py            # 程序入口
│   ├── core/              # 核心模块
│   │   ├── config_manager.py    # 配置管理
│   │   ├── logger_setup.py      # 日志系统
│   │   └── exceptions.py        # 异常定义
│   ├── automation/        # 自动化模块
│   │   ├── browser_connector.py # 浏览器连接器
│   │   ├── video_monitor.py     # 视频监视器
│   │   ├── popup_detector.py    # 弹窗探测器
│   │   ├── ocr_engine.py        # OCR引擎
│   │   ├── answer_executor.py   # 答题执行器
│   │   ├── quiz_processor.py   # 测验处理器
│   │   ├── workflow_controller.py # 工作流控制器
│   │   ├── chaoxing_adapter.py  # 超星学习通适配器 ⭐
│   │   └── login_manager.py     # 登录管理器 ⭐
│   ├── ai/               # AI模块
│   │   └── qwen_local_model.py  # Qwen本地模型
│   └── gui/              # GUI模块
│       ├── main_window.py       # 主窗口
│       ├── config_dialog.py     # 配置对话框
│       └── about_dialog.py      # 关于对话框
├── config/               # 配置文件
│   └── default_config.yaml
├── tests/                # 测试文件
├── setup.py              # 一键安装脚本
├── download_model.py     # 模型下载脚本
├── launch.py             # 启动脚本
├── 启动.bat              # Windows启动脚本
├── requirements.txt      # 依赖列表
├── requirements-minimal.txt  # 最小化依赖
├── README.md            # 项目说明
├── QUICK_START.md       # 快速开始指南
├── SETUP.md             # 详细安装文档
├── FAQ.md               # 常见问题
└── docs/                # 文档目录
    ├── 超星学习通网页结构分析.md
    ├── 自动化实现说明.md
    └── 登录功能说明.md
```

## 🔧 开发指南

### 添加新功能

1. **创建新模块** - 在相应目录下创建新文件
2. **定义接口** - 遵循项目的接口规范
3. **添加测试** - 在tests目录下添加测试文件
4. **更新文档** - 更新README和API文档

### 代码规范

- 遵循PEP 8 Python编码规范
- 使用类型提示 (Type Hints)
- 添加完整的文档字符串
- 保持函数和类的单一职责

## 🤝 贡献指南

欢迎提交Issue和Pull Request来改进项目！

### 提交Issue

- 使用Issue模板描述问题
- 提供复现步骤和环境信息
- 添加相关日志和截图

### 提交Pull Request

1. Fork项目并创建功能分支
2. 提交清晰的commit信息
3. 添加或更新测试
4. 更新相关文档
5. 提交Pull Request并描述变更

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## ⚠️ 免责声明

**重要提醒**：

1. 本软件仅供学习和研究使用
2. 用户需自行承担使用风险
3. 请遵守所在学校和教育平台的规定
4. 不建议在正式考试或重要评估中使用
5. 开发者不对任何滥用行为负责

## 🙏 致谢

感谢以下开源项目和技术的支持：

- [Selenium](https://www.selenium.dev/) - Web自动化测试框架
- [OpenCV](https://opencv.org/) - 计算机视觉库
- [PyTesseract](https://github.com/madmaze/pytesseract) - OCR接口
- [Transformers](https://huggingface.co/transformers/) - 自然语言处理库
- [PyTorch](https://pytorch.org/) - 深度学习框架
- [Qwen](https://github.com/QwenLM/Qwen) - 开源大语言模型

## 📞 联系方式

- 项目仓库地址：请以实际托管地址为准（示例链接已移除）
- Issue 反馈：使用仓库自带的 Issue 区或通过贡献者渠道反馈

---

<div align="center">
  <p><strong>启真网课自动化软件</strong></p>
  <p>让学习更高效，让技术更有温度 ❤️</p>
</div>
