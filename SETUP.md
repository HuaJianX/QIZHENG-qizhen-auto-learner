# 启真网课自动化软件 - 安装配置指南

本指南将详细介绍如何安装和配置启真网课自动化软件，确保您能够顺利使用所有功能。

## 📋 目录

1. [系统要求](#系统要求)
2. [环境准备](#环境准备)
3. [安装步骤](#安装步骤)
4. [配置说明](#配置说明)
5. [验证安装](#验证安装)
6. [常见问题](#常见问题)
7. [高级配置](#高级配置)

## 🖥️ 系统要求

### 操作系统
- **Windows 10/11** (64位) - 推荐
- **Windows 8.1** (64位) - 兼容
- **Windows 7** (64位) - 有限支持

### 硬件要求

#### 最低配置
- **CPU**: Intel Core i3 或同等级别
- **内存**: 4GB RAM
- **存储**: 2GB 可用空间
- **显卡**: 集成显卡

#### 推荐配置
- **CPU**: Intel Core i5/i7 或 AMD Ryzen 5/7
- **内存**: 8GB RAM 或更高
- **存储**: 10GB SSD 可用空间
- **显卡**: NVIDIA GTX 1060 或更高（支持CUDA加速）

### 软件依赖

#### 必需软件
- **Python**: 3.8, 3.9, 3.10, 3.11 或 3.12
- **浏览器**: Chrome 90+, Edge 90+, Firefox 88+
- **Tesseract OCR**: 5.0 或更高版本

#### 可选软件
- **Git**: 用于克隆项目
- **Visual Studio Code**: 推荐的代码编辑器
- **CUDA Toolkit**: 11.8 或更高版本（GPU加速）

## 🔧 环境准备

### 1. 安装Python

#### Windows系统：

1. 访问 [Python官网](https://www.python.org/downloads/)
2. 下载 Python 3.8+ 的 Windows 安装程序
3. 运行安装程序，**重要**：勾选 "Add Python to PATH"
4. 选择 "Customize installation"
5. 确保勾选所有可选功能，特别是 pip
6. 完成安装

#### 验证Python安装：
```cmd
python --version
pip --version
```

### 2. 安装Git（可选）

1. 访问 [Git官网](https://git-scm.com/download/win)
2. 下载并安装 Git for Windows
3. 安装时保持默认设置即可

## 📦 安装步骤

### 方法1：使用Git克隆（推荐）

```bash
git clone https://github.com/yourusername/qizhen-auto-learner.git
cd qizhen-auto-learner
```

### 方法2：下载ZIP包

1. 访问项目GitHub页面
2. 点击 "Code" -> "Download ZIP"
3. 解压到任意目录
4. 打开命令行，进入解压后的目录

### 安装Python依赖

```bash
# 升级pip到最新版本
python -m pip install --upgrade pip

# 安装项目依赖
pip install -r requirements.txt
```

### 安装Tesseract OCR

#### Windows系统详细步骤：

1. **下载安装程序**
   - 访问：[https://github.com/UB-Mannheim/tesseract/wiki](https://github.com/UB-Mannheim/tesseract/wiki)
   - 下载最新的 `tesseract-ocr-w64-setup-v5.x.x.x.exe`

2. **运行安装程序**
   - 双击下载的安装程序
   - 按照向导进行安装
   - **重要**：记住安装路径，通常是 `C:\Program Files\Tesseract-OCR`

3. **配置环境变量**
   - 右键"此电脑" -> "属性" -> "高级系统设置"
   - 点击"环境变量"
   - 在"系统变量"中找到 "Path"
   - 点击"编辑"，添加Tesseract安装路径
   - 确认保存所有更改

4. **验证安装**
   ```cmd
   tesseract --version
   ```

5. **安装中文语言包**
   - 访问：[https://github.com/tesseract-ocr/tessdata](https://github.com/tesseract-ocr/tessdata)
   - 下载 `chi_sim.traineddata` 和 `eng.traineddata`
   - 将文件复制到 `C:\Program Files\Tesseract-OCR\tessdata` 目录

### 验证安装

运行以下命令验证所有组件是否安装正确：

```bash
# 验证Python和依赖
python --version
pip list

# 验证Tesseract
tesseract --version

# 验证浏览器驱动
python -c "from webdriver_manager.chrome import ChromeDriverManager; print('ChromeDriver OK')"
```

## ⚙️ 配置说明

### 配置文件结构

项目使用YAML格式的配置文件，位于 `config/default_config.yaml`：

```yaml
# 浏览器配置
browser:
  type: "chrome"                    # 浏览器类型: chrome, edge, firefox
  debug_port: 9222                  # 远程调试端口
  headless: false                   # 无头模式
  window_size: [1920, 1080]         # 窗口大小

# AI模型配置
ai:
  model_name: "Qwen/Qwen-1.8B-Chat" # AI模型名称
  device: "auto"                    # 运行设备: auto, cuda, cpu
  use_quantization: true            # 使用量化
  quantization_bits: 8              # 量化位数: 4, 8

# 监控配置
monitoring:
  check_interval: 2.0               # 检查间隔(秒)
  video_poll_interval: 1.0          # 视频轮询间隔
  popup_check_interval: 0.5         # 弹窗检测间隔

# OCR配置
ocr:
  language: "chi_sim+eng"           # 识别语言
  confidence_threshold: 30          # 置信度阈值
  preprocess: true                  # 图像预处理
```

### 自定义配置

1. **复制默认配置文件**
   ```bash
   copy config\default_config.yaml config\my_config.yaml
   ```

2. **修改配置**
   - 使用文本编辑器打开配置文件
   - 根据需要修改参数
   - 保存文件

3. **使用自定义配置启动**
   ```bash
   python src/main.py --config config/my_config.yaml
   ```

## 🚀 首次运行

### 1. 启动程序

```bash
# 启动GUI界面
python src/main.py

# 或使用命令行模式
python src/main.py --cli
```

### 2. 运行演示

```bash
# 运行演示模式
python src/main.py --cli --demo
```

### 3. 运行测试

```bash
# 运行功能测试
python src/main.py --cli --test
```

## 🔍 验证安装

### 1. 基本功能测试

运行以下测试验证各组件是否正常工作：

```bash
# 测试浏览器连接
python tests/test_browser_connector.py

# 测试OCR功能
python -c "import pytesseract; print(pytesseract.get_languages())"

# 测试AI模型
python -c "from transformers import AutoTokenizer; print('Transformers OK')"
```

### 2. 完整系统测试

```bash
# 运行完整测试套件
python -m pytest tests/ -v
```

## ❓ 常见问题

### Q1: 安装依赖时出现错误

**问题**：`pip install -r requirements.txt` 失败

**解决方案**：
1. 确保Python版本符合要求
2. 尝试使用管理员权限运行命令提示符
3. 更新pip和setuptools：
   ```bash
   python -m pip install --upgrade pip setuptools wheel
   ```
4. 逐个安装依赖包，找出问题包

### Q2: Tesseract安装后无法识别

**问题**：`pytesseract.pytesseract.TesseractNotFoundError`

**解决方案**：
1. 检查Tesseract是否安装正确
2. 确认环境变量配置正确
3. 在代码中指定Tesseract路径：
   ```python
   import pytesseract
   pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
   ```

### Q3: 浏览器驱动问题

**问题**：`selenium.common.exceptions.SessionNotCreatedException`

**解决方案**：
1. 确保浏览器版本与驱动版本匹配
2. 使用WebDriver-Manager自动管理驱动：
   ```python
   from webdriver_manager.chrome import ChromeDriverManager
   driver = webdriver.Chrome(ChromeDriverManager().install())
   ```
3. 手动下载对应版本的浏览器驱动

### Q4: AI模型下载失败

**问题**：模型下载超时或失败

**解决方案**：
1. 检查网络连接
2. 设置代理（如果需要）：
   ```bash
   set HTTP_PROXY=http://your-proxy:port
   set HTTPS_PROXY=http://your-proxy:port
   ```
3. 使用国内镜像源
4. 手动下载模型文件

### Q5: 内存不足错误

**问题**：`torch.cuda.OutOfMemoryError` 或系统内存不足

**解决方案**：
1. 启用模型量化（在配置文件中设置）
2. 使用CPU模式运行
3. 关闭其他占用内存的程序
4. 增加虚拟内存

## 🔧 高级配置

### GPU加速配置

如果使用NVIDIA显卡进行AI加速：

1. **安装CUDA Toolkit**
   - 下载地址：[https://developer.nvidia.com/cuda-toolkit](https://developer.nvidia.com/cuda-toolkit)
   - 选择适合的版本（推荐11.8或更高）

2. **安装PyTorch with CUDA**
   ```bash
   pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
   ```

3. **修改配置文件**
   ```yaml
   ai:
     device: "cuda"           # 使用GPU
     use_quantization: false  # GPU模式下可关闭量化
   ```

### 代理配置

如果需要使用代理：

```yaml
network:
  proxy:
    http: "http://proxy.example.com:8080"
    https: "http://proxy.example.com:8080"
    no_proxy: "localhost,127.0.0.1"
```

### 自定义浏览器配置

```yaml
browser:
  user_data_dir: "C:/Users/YourUser/AppData/Local/Google/Chrome/User Data"
  profile_name: "Default"
  extensions: []  # 加载的扩展
  user_agent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
```

## 🛡️ 安全注意事项

1. **账号安全**
   - 不要在公共计算机上保存登录信息
   - 定期更换密码
   - 启用两步验证

2. **软件安全**
   - 仅从官方源下载软件
   - 保持软件更新
   - 使用杀毒软件扫描

3. **使用规范**
   - 遵守学校规定
   - 合理使用自动化功能
   - 不影响正常学习

## 🆘 获取帮助

### 文档资源
- [项目Wiki](https://github.com/yourusername/qizhen-auto-learner/wiki)
- [API文档](https://qizhen-auto-learner.readthedocs.io)
- [FAQ页面](https://github.com/yourusername/qizhen-auto-learner/blob/main/FAQ.md)

### 社区支持
- [GitHub Issues](https://github.com/yourusername/qizhen-auto-learner/issues)
- [Discussion论坛](https://github.com/yourusername/qizhen-auto-learner/discussions)
- [QQ群]: 123456789
- [微信群]: 扫描二维码加入

### 技术支持
- 邮箱: support@qizhen-auto.com
- 微信: QizhenSupport
- QQ: 123456789

## 📄 更新日志

### v1.0.0 (2024-01-01)
- ✨ 初始版本发布
- 🎬 视频自动播放功能
- 🧠 AI智能答题功能
- 👁️ 视觉弹窗检测
- 📝 OCR文字识别
- 🖥️ 图形用户界面
- 📊 完整的测试套件

---

**恭喜！您已完成启真网课自动化软件的安装和配置。**

如遇到问题，请查看[常见问题](#常见问题)部分或访问我们的[GitHub Issues](https://github.com/yourusername/qizhen-auto-learner/issues)获取帮助。

祝您使用愉快！🎉