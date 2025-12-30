# 🚀 快速开始指南

## 一键安装（推荐）

### Windows系统

1. **运行安装脚本**
   ```bash
   python setup.py
   ```
   
   脚本会自动：
   - ✅ 检查Python版本
   - ✅ 安装所有依赖包
   - ✅ 创建必要目录
   - ✅ 配置AI模型
   - ✅ 创建启动脚本

2. **安装Tesseract OCR**（如果未安装）
   - 访问：https://github.com/UB-Mannheim/tesseract/wiki
   - 下载并安装最新版本
   - 将安装路径添加到系统PATH环境变量

3. **启动程序**
   ```bash
   # 方式1: 双击运行
   启动.bat
   
   # 方式2: 命令行运行
   python launch.py
   
   # 方式3: 直接运行
   python src/main.py
   ```

## 手动安装

### 1. 安装Python依赖

```bash
# 升级pip
python -m pip install --upgrade pip

# 安装依赖（使用国内镜像加速）
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 2. 安装Tesseract OCR

**Windows系统：**
1. 下载安装程序：https://github.com/UB-Mannheim/tesseract/wiki
2. 安装到默认路径：`C:\Program Files\Tesseract-OCR`
3. 添加到PATH环境变量
4. 下载中文语言包：https://github.com/tesseract-ocr/tessdata
   - 下载 `chi_sim.traineddata`
   - 放到 `C:\Program Files\Tesseract-OCR\tessdata\`

**验证安装：**
```bash
tesseract --version
```

### 3. 下载AI模型（可选）

首次运行时会自动下载，也可以手动下载：

```bash
# 下载轻量级模型（推荐，约1GB）
python download_model.py --model tiny --mirror

# 下载标准模型（约3.5GB）
python download_model.py --model small --mirror

# 查看所有可用模型
python download_model.py --list
```

## 使用说明

### 基本使用流程

1. **启动程序**
   ```bash
   python src/main.py
   ```

2. **在GUI界面中：**
   - 输入目标URL（学习通页面地址）
   - 选择自动化模式
   - 点击"开始自动化"

3. **监控状态**
   - 在"状态监控"页面查看实时状态
   - 在"运行日志"页面查看详细日志

### 命令行模式

```bash
# 运行演示模式
python src/main.py --cli --demo

# 运行测试模式
python src/main.py --cli --test

# 自动化指定页面
python src/main.py --cli --url "https://your-url.com"
```

## 常见问题

### Q: 安装依赖时出错？

**A:** 尝试以下解决方案：
1. 使用管理员权限运行命令提示符
2. 升级pip：`python -m pip install --upgrade pip setuptools wheel`
3. 使用国内镜像：`pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple`

### Q: Tesseract找不到？

**A:** 
1. 确认Tesseract已安装
2. 检查环境变量PATH是否包含Tesseract路径
3. 或在代码中指定路径（见SETUP.md）

### Q: AI模型下载失败？

**A:**
1. 使用镜像源：`python download_model.py --model tiny --mirror`
2. 检查网络连接
3. 使用VPN或代理
4. 手动下载模型文件

### Q: 内存不足？

**A:**
1. 使用轻量级模型（tiny）
2. 在配置文件中启用量化：`use_quantization: true`
3. 使用CPU模式：`device: "cpu"`
4. 关闭其他占用内存的程序

## 配置说明

配置文件位置：`config/default_config.yaml`

主要配置项：
- **浏览器类型**: `browser.type` (chrome/edge/firefox)
- **AI模型**: `ai.model_name` (选择适合的模型)
- **设备**: `ai.device` (auto/cuda/cpu)
- **量化**: `ai.use_quantization` (true/false)

## 下一步

- 📖 查看 [完整文档](SETUP.md) 了解详细配置
- 🐛 遇到问题？查看 [FAQ](FAQ.md)
- 💡 查看 [项目说明](README.md) 了解更多功能

---

**祝您使用愉快！** 🎉

