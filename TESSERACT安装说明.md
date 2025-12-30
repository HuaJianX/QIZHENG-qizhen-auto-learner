# Tesseract OCR 安装说明

## 当前状态

✅ **Tesseract OCR 已安装**
- 版本: 5.5.0.20241111
- 安装路径: `C:\Program Files\Tesseract-OCR`
- 英文语言包: ✅ 已安装

❌ **中文语言包未安装**
- 需要下载: `chi_sim.traineddata`

## 安装中文语言包

### 方法1：使用脚本下载（需要管理员权限）

1. **以管理员身份运行命令提示符**
   - 右键点击"命令提示符"或"PowerShell"
   - 选择"以管理员身份运行"

2. **运行下载脚本**
   ```bash
   cd "D:\启真\qizhen-auto-learner"
   python download_tesseract_lang.py
   ```

### 方法2：手动下载（推荐）

1. **下载中文语言包**
   - 访问: https://github.com/tesseract-ocr/tessdata/raw/main/chi_sim.traineddata
   - 或访问: https://github.com/tesseract-ocr/tessdata
   - 下载 `chi_sim.traineddata` 文件

2. **复制到Tesseract目录**
   - 目标路径: `C:\Program Files\Tesseract-OCR\tessdata\chi_sim.traineddata`
   - 需要管理员权限才能复制到 Program Files 目录
   - 如果提示权限不足，右键文件 -> 属性 -> 安全 -> 编辑权限

### 方法3：使用Tesseract安装程序重新安装

1. 重新运行Tesseract安装程序
2. 在安装过程中选择安装中文语言包
3. 或使用安装程序的"Additional language data"选项

## 验证安装

安装完成后，运行以下命令验证：

```bash
# 查看已安装的语言包
tesseract --list-langs

# 应该看到：
# chi_sim
# eng
```

## 测试OCR功能

```bash
# 测试中文识别（需要准备一张包含中文的图片）
tesseract test_image.png output -l chi_sim
```

## 常见问题

### Q: 提示权限不足？

**A:** 需要管理员权限才能写入 Program Files 目录
- 方法1：以管理员身份运行命令提示符
- 方法2：手动下载后复制文件（需要管理员权限）
- 方法3：修改文件夹权限（不推荐）

### Q: 下载速度慢？

**A:** 可以：
1. 使用VPN或代理
2. 使用GitHub镜像站点
3. 从其他源下载语言包

### Q: 找不到tessdata目录？

**A:** 检查Tesseract安装路径：
- 默认路径: `C:\Program Files\Tesseract-OCR\tessdata`
- 如果安装在其他位置，请手动指定路径

---

**安装完成后，请重新运行程序测试OCR功能！**

