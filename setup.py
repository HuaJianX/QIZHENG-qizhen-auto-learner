
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
启真网课自动化软件 - 一键安装配置脚本
自动安装依赖、配置环境、下载模型
"""

import os
import sys
import subprocess
import platform
import shutil
from pathlib import Path
import urllib.request
import json

# 颜色输出
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    END = '\033[0m'
    BOLD = '\033[1m'

def print_step(step, message):
    """打印步骤信息"""
    print(f"\n{Colors.BOLD}{Colors.BLUE}[{step}]{Colors.END} {message}")

def print_success(message):
    """打印成功信息"""
    print(f"{Colors.GREEN}✓{Colors.END} {message}")

def print_warning(message):
    """打印警告信息"""
    print(f"{Colors.YELLOW}⚠{Colors.END} {message}")

def print_error(message):
    """打印错误信息"""
    print(f"{Colors.RED}✗{Colors.END} {message}")

def check_python_version():
    """检查Python版本"""
    print_step("1", "检查Python版本...")
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print_error(f"需要Python 3.8或更高版本，当前版本: {version.major}.{version.minor}")
        return False
    print_success(f"Python版本: {version.major}.{version.minor}.{version.micro}")
    return True

def check_pip():
    """检查并升级pip"""
    print_step("2", "检查pip...")
    try:
        result = subprocess.run([sys.executable, "-m", "pip", "--version"], 
                              capture_output=True, text=True)
        if result.returncode == 0:
            print_success("pip已安装")
            # 升级pip
            print("正在升级pip...")
            subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "pip"],
                         check=False)
            return True
    except Exception as e:
        print_error(f"检查pip失败: {e}")
        return False
    return False

def install_dependencies():
    """安装Python依赖"""
    print_step("3", "安装Python依赖包...")
    
    # 选择安装模式
    print("\n安装模式:")
    print("1. 完整安装（推荐，包含所有功能）")
    print("2. 最小化安装（仅核心功能，不包含AI模型）")
    
    install_mode = input("请选择 (1/2，默认1): ").strip() or "1"
    
    if install_mode == "2":
        requirements_file = Path(__file__).parent / "requirements-minimal.txt"
        print_warning("选择最小化安装，AI功能将不可用")
    else:
        requirements_file = Path(__file__).parent / "requirements.txt"
    
    if not requirements_file.exists():
        print_error(f"找不到依赖文件: {requirements_file}")
        return False
    
    try:
        # 使用国内镜像源加速（可选）
        use_mirror = input("\n是否使用国内镜像源加速下载？(y/n，默认y): ").strip().lower()
        if use_mirror in ['', 'y', 'yes']:
            mirror_url = "https://pypi.tuna.tsinghua.edu.cn/simple"
            print(f"使用镜像源: {mirror_url}")
            cmd = [sys.executable, "-m", "pip", "install", "-r", str(requirements_file),
                   "-i", mirror_url]
        else:
            cmd = [sys.executable, "-m", "pip", "install", "-r", str(requirements_file)]
        
        print("正在安装依赖，这可能需要几分钟...")
        result = subprocess.run(cmd, check=False)
        
        if result.returncode == 0:
            print_success("依赖安装完成")
            return True
        else:
            print_warning("部分依赖可能安装失败，请检查错误信息")
            return False
            
    except Exception as e:
        print_error(f"安装依赖失败: {e}")
        return False

def check_tesseract():
    """检查Tesseract OCR"""
    print_step("4", "检查Tesseract OCR...")
    
    # 检查是否已安装
    tesseract_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ]
    
    tesseract_found = False
    for path in tesseract_paths:
        if Path(path).exists():
            print_success(f"Tesseract已安装: {path}")
            tesseract_found = True
            break
    
    if not tesseract_found:
        print_warning("未检测到Tesseract OCR")
        print("\n请按照以下步骤安装Tesseract OCR:")
        print("1. 访问: https://github.com/UB-Mannheim/tesseract/wiki")
        print("2. 下载并安装最新版本的Tesseract")
        print("3. 安装时记住安装路径（通常是 C:\\Program Files\\Tesseract-OCR）")
        print("4. 将安装路径添加到系统环境变量PATH中")
        print("5. 下载中文语言包: https://github.com/tesseract-ocr/tessdata")
        print("   - 下载 chi_sim.traineddata")
        print("   - 放到 Tesseract安装目录\\tessdata 文件夹中")
        
        install_now = input("\n是否现在打开下载页面？(y/n): ").strip().lower()
        if install_now in ['y', 'yes']:
            import webbrowser
            webbrowser.open("https://github.com/UB-Mannheim/tesseract/wiki")
    
    return True

def create_directories():
    """创建必要的目录"""
    print_step("5", "创建项目目录...")
    
    directories = [
        "logs",
        "models",
        "cache",
        "screenshots",
        "screenshots/popups"
    ]
    
    project_root = Path(__file__).parent
    for dir_name in directories:
        dir_path = project_root / dir_name
        dir_path.mkdir(parents=True, exist_ok=True)
        print_success(f"创建目录: {dir_name}")
    
    return True

def setup_ai_model():
    """配置AI模型"""
    print_step("6", "配置AI模型...")
    
    print("\nAI模型选项:")
    print("1. 使用轻量级模型 (推荐，约1-2GB，适合大多数用户)")
    print("2. 使用完整模型 (约3-4GB，效果更好但需要更多资源)")
    print("3. 跳过模型配置 (稍后手动配置)")
    
    choice = input("\n请选择 (1/2/3，默认1): ").strip() or "1"
    
    if choice == "3":
        print_warning("已跳过AI模型配置，您可以在config/default_config.yaml中手动配置")
        return True
    
    # 更新配置文件
    config_file = Path(__file__).parent / "config" / "default_config.yaml"
    if config_file.exists():
        try:
            import yaml
            with open(config_file, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            
            if choice == "1":
                # 使用更轻量级的模型
                config['ai']['model_name'] = "Qwen/Qwen2-0.5B-Instruct"
                print_success("已配置轻量级模型: Qwen2-0.5B-Instruct")
            elif choice == "2":
                config['ai']['model_name'] = "Qwen/Qwen-1.8B-Chat"
                print_success("已配置完整模型: Qwen-1.8B-Chat")
            
            with open(config_file, 'w', encoding='utf-8') as f:
                yaml.dump(config, f, allow_unicode=True, default_flow_style=False)
            
            print("\n注意: 首次运行时，模型会自动从HuggingFace下载")
            print("如果下载速度慢，可以:")
            print("1. 使用代理或VPN")
            print("2. 使用HuggingFace镜像站点")
            print("3. 手动下载模型文件到 models 目录")
            
        except Exception as e:
            print_warning(f"更新配置文件失败: {e}")
    
    return True

def create_launcher_scripts():
    """创建启动脚本"""
    print_step("7", "创建启动脚本...")
    
    project_root = Path(__file__).parent
    python_exe = sys.executable
    
    # Windows批处理脚本
    if platform.system() == "Windows":
        bat_content = """@echo off
chcp 65001 >nul
cd /d "%~dp0"
python src\\main.py %*
if errorlevel 1 (
    echo.
    echo 启动失败，请确保已安装Python并运行了 setup.py
    pause
)
"""
        bat_file = project_root / "启动.bat"
        with open(bat_file, 'w', encoding='utf-8') as f:
            f.write(bat_content)
        print_success(f"创建启动脚本: {bat_file.name}")
    
    # Python启动脚本
    launcher_content = f"""#!/usr/bin/env python3
# -*- coding: utf-8 -*-
\"\"\"
启真网课自动化软件 - 快速启动脚本
\"\"\"

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 启动主程序
if __name__ == "__main__":
    from src.main import main
    main()
"""
    launcher_file = project_root / "launch.py"
    with open(launcher_file, 'w', encoding='utf-8') as f:
        f.write(launcher_content)
    print_success(f"创建启动脚本: {launcher_file.name}")
    
    return True

def verify_installation():
    """验证安装"""
    print_step("8", "验证安装...")
    
    checks = []
    
    # 检查关键依赖
    try:
        import selenium
        checks.append(("Selenium", True))
    except ImportError:
        checks.append(("Selenium", False))
    
    try:
        import cv2
        checks.append(("OpenCV", True))
    except ImportError:
        checks.append(("OpenCV", False))
    
    try:
        import pytesseract
        checks.append(("PyTesseract", True))
    except ImportError:
        checks.append(("PyTesseract", False))
    
    try:
        import transformers
        checks.append(("Transformers", True))
    except ImportError:
        checks.append(("Transformers", False))
    
    try:
        import torch
        checks.append(("PyTorch", True))
    except ImportError:
        checks.append(("PyTorch", False))
    
    # 显示检查结果
    all_ok = True
    for name, status in checks:
        if status:
            print_success(f"{name} 已安装")
        else:
            print_error(f"{name} 未安装")
            all_ok = False
    
    return all_ok

def main():
    """主函数"""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*60}")
    print("启真网课自动化软件 - 一键安装配置")
    print(f"{'='*60}{Colors.END}\n")
    
    steps = [
        ("检查Python版本", check_python_version),
        ("检查pip", check_pip),
        ("安装依赖", install_dependencies),
        ("检查Tesseract", check_tesseract),
        ("创建目录", create_directories),
        ("配置AI模型", setup_ai_model),
        ("创建启动脚本", create_launcher_scripts),
        ("验证安装", verify_installation),
    ]
    
    for step_name, step_func in steps:
        try:
            if not step_func():
                print_error(f"{step_name}失败")
                if step_name in ["检查Python版本", "检查pip"]:
                    print("\n安装已终止，请解决上述问题后重试")
                    sys.exit(1)
        except KeyboardInterrupt:
            print("\n\n安装已取消")
            sys.exit(1)
        except Exception as e:
            print_error(f"{step_name}时发生错误: {e}")
            print_warning("继续执行后续步骤...")
    
    print(f"\n{Colors.BOLD}{Colors.GREEN}{'='*60}")
    print("安装完成！")
    print(f"{'='*60}{Colors.END}\n")
    
    print("下一步:")
    print("1. 如果Tesseract未安装，请先安装Tesseract OCR")
    print("2. 运行以下命令启动程序:")
    if platform.system() == "Windows":
        print("   - 双击 启动.bat")
        print("   - 或运行: python launch.py")
    else:
        print("   - python launch.py")
    print("   - 或运行: python src/main.py")
    print("\n祝您使用愉快！")

if __name__ == "__main__":
    main()

