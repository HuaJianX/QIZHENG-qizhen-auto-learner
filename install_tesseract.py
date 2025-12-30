#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tesseract OCR 安装辅助脚本
帮助用户下载和配置Tesseract OCR
"""

import os
import sys
import subprocess
import platform
import webbrowser
from pathlib import Path
import urllib.request
import shutil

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
    print(f"{Colors.GREEN}[OK]{Colors.END} {message}")

def print_warning(message):
    """打印警告信息"""
    print(f"{Colors.YELLOW}[!]{Colors.END} {message}")

def print_error(message):
    """打印错误信息"""
    print(f"{Colors.RED}[X]{Colors.END} {message}")

def print_info(message):
    """打印信息"""
    print(f"{Colors.BLUE}ℹ{Colors.END} {message}")

def check_tesseract_installed():
    """检查Tesseract是否已安装"""
    print_step("1", "检查Tesseract OCR安装状态...")
    
    try:
        result = subprocess.run(
            ["tesseract", "--version"],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            version_info = result.stdout.split('\n')[0]
            print_success(f"Tesseract已安装: {version_info}")
            
            # 检查安装路径
            tesseract_paths = [
                r"C:\Program Files\Tesseract-OCR\tesseract.exe",
                r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            ]
            
            for path in tesseract_paths:
                if Path(path).exists():
                    print_success(f"安装路径: {path}")
                    return True, path
            
            return True, None
    except FileNotFoundError:
        print_warning("未检测到Tesseract OCR")
        return False, None
    except Exception as e:
        print_warning(f"检查时出错: {e}")
        return False, None

def check_chinese_language_pack(tesseract_path=None):
    """检查中文语言包"""
    print_step("2", "检查中文语言包...")
    
    # 确定tessdata目录
    tessdata_paths = []
    if tesseract_path:
        tessdata_path = Path(tesseract_path).parent / "tessdata"
        tessdata_paths.append(tessdata_path)
    else:
        tessdata_paths.extend([
            Path(r"C:\Program Files\Tesseract-OCR\tessdata"),
            Path(r"C:\Program Files (x86)\Tesseract-OCR\tessdata"),
        ])
    
    chi_sim_found = False
    eng_found = False
    
    for tessdata_path in tessdata_paths:
        if tessdata_path.exists():
            chi_sim_file = tessdata_path / "chi_sim.traineddata"
            eng_file = tessdata_path / "eng.traineddata"
            
            if chi_sim_file.exists():
                print_success(f"中文语言包已安装: {chi_sim_file}")
                chi_sim_found = True
            else:
                print_warning(f"未找到中文语言包: {chi_sim_file}")
            
            if eng_file.exists():
                print_success(f"英文语言包已安装: {eng_file}")
                eng_found = True
            else:
                print_warning(f"未找到英文语言包: {eng_file}")
            
            if chi_sim_found and eng_found:
                return True, tessdata_path
    
    return False, tessdata_paths[0] if tessdata_paths else None

def download_tesseract_installer():
    """打开Tesseract下载页面"""
    print_step("3", "打开Tesseract OCR下载页面...")
    
    download_url = "https://github.com/UB-Mannheim/tesseract/wiki"
    print_info(f"下载地址: {download_url}")
    print_info("请下载最新版本的安装程序（tesseract-ocr-w64-setup-*.exe）")
    
    open_browser = input("\n是否现在打开下载页面？(y/n，默认y): ").strip().lower()
    if open_browser in ['', 'y', 'yes']:
        try:
            webbrowser.open(download_url)
            print_success("已打开下载页面")
        except Exception as e:
            print_warning(f"无法打开浏览器: {e}")
            print_info(f"请手动访问: {download_url}")

def download_language_pack(tessdata_path):
    """下载语言包"""
    print_step("4", "下载中文语言包...")
    
    if not tessdata_path:
        print_error("无法确定tessdata目录，请手动下载语言包")
        return False
    
    tessdata_path = Path(tessdata_path)
    tessdata_path.mkdir(parents=True, exist_ok=True)
    
    language_packs = {
        "chi_sim.traineddata": "https://github.com/tesseract-ocr/tessdata/raw/main/chi_sim.traineddata",
        "eng.traineddata": "https://github.com/tesseract-ocr/tessdata/raw/main/eng.traineddata"
    }
    
    for filename, url in language_packs.items():
        file_path = tessdata_path / filename
        if file_path.exists():
            print_success(f"{filename} 已存在，跳过下载")
            continue
        
        print_info(f"正在下载 {filename}...")
        try:
            urllib.request.urlretrieve(url, file_path)
            print_success(f"{filename} 下载完成")
        except Exception as e:
            print_error(f"下载 {filename} 失败: {e}")
            print_info(f"请手动下载: {url}")
            print_info(f"保存到: {file_path}")
            return False
    
    return True

def check_environment_variable():
    """检查环境变量配置"""
    print_step("5", "检查环境变量配置...")
    
    tesseract_paths = [
        r"C:\Program Files\Tesseract-OCR",
        r"C:\Program Files (x86)\Tesseract-OCR",
    ]
    
    tesseract_found = False
    for path in tesseract_paths:
        if Path(path).exists():
            tesseract_found = True
            break
    
    if not tesseract_found:
        print_warning("未找到Tesseract安装目录")
        return False
    
    # 检查PATH环境变量
    path_env = os.environ.get('PATH', '')
    for tesseract_path in tesseract_paths:
        if tesseract_path in path_env:
            print_success("环境变量PATH已配置")
            return True
    
    print_warning("环境变量PATH未配置")
    print_info("\n请按照以下步骤配置环境变量：")
    print_info("1. 右键'此电脑' -> '属性' -> '高级系统设置'")
    print_info("2. 点击'环境变量'")
    print_info("3. 在'系统变量'中找到'Path'，点击'编辑'")
    print_info("4. 点击'新建'，添加Tesseract安装路径（通常是 C:\\Program Files\\Tesseract-OCR）")
    print_info("5. 点击'确定'保存所有更改")
    print_info("6. 重新打开命令提示符或PowerShell")
    
    return False

def provide_installation_guide():
    """提供安装指南"""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*60}")
    print("Tesseract OCR 安装指南")
    print(f"{'='*60}{Colors.END}\n")
    
    print("安装步骤：")
    print("\n1. 下载安装程序")
    print("   - 访问: https://github.com/UB-Mannheim/tesseract/wiki")
    print("   - 下载最新版本的 tesseract-ocr-w64-setup-*.exe")
    
    print("\n2. 运行安装程序")
    print("   - 双击下载的安装程序")
    print("   - 建议安装到默认路径: C:\\Program Files\\Tesseract-OCR")
    print("   - 安装过程中可以选择安装语言包（可选）")
    
    print("\n3. 配置环境变量")
    print("   - 右键'此电脑' -> '属性' -> '高级系统设置'")
    print("   - 点击'环境变量'")
    print("   - 在'系统变量'中找到'Path'，点击'编辑'")
    print("   - 添加Tesseract安装路径到PATH")
    
    print("\n4. 下载中文语言包（如果安装时未选择）")
    print("   - 访问: https://github.com/tesseract-ocr/tessdata")
    print("   - 下载 chi_sim.traineddata")
    print("   - 放到 C:\\Program Files\\Tesseract-OCR\\tessdata\\")
    
    print("\n5. 验证安装")
    print("   - 打开新的命令提示符或PowerShell")
    print("   - 运行: tesseract --version")
    print("   - 应该显示版本信息")

def main():
    """主函数"""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*60}")
    print("Tesseract OCR 安装辅助工具")
    print(f"{'='*60}{Colors.END}\n")
    
    # 检查是否已安装
    is_installed, tesseract_path = check_tesseract_installed()
    
    if is_installed:
        # 检查语言包
        lang_ok, tessdata_path = check_chinese_language_pack(tesseract_path)
        
        if not lang_ok:
            download = input("\n是否下载中文语言包？(y/n，默认y): ").strip().lower()
            if download in ['', 'y', 'yes']:
                if tessdata_path:
                    download_language_pack(tessdata_path)
                else:
                    print_warning("无法确定tessdata目录，请手动下载语言包")
        
        # 检查环境变量
        env_ok = check_environment_variable()
        
        if lang_ok and env_ok:
            print(f"\n{Colors.BOLD}{Colors.GREEN}{'='*60}")
            print("Tesseract OCR 已正确安装和配置！")
            print(f"{'='*60}{Colors.END}\n")
            return
        
        print_warning("Tesseract已安装，但配置可能不完整")
        print_info("请按照上述提示完成配置")
    else:
        # 未安装，提供安装指南
        provide_installation_guide()
        
        download_tesseract_installer()
        
        print(f"\n{Colors.YELLOW}安装完成后，请重新运行此脚本进行验证。{Colors.END}")
        
        # 询问是否已安装
        installed = input("\n是否已完成安装？(y/n): ").strip().lower()
        if installed in ['y', 'yes']:
            # 重新检查
            is_installed, tesseract_path = check_tesseract_installed()
            if is_installed:
                lang_ok, tessdata_path = check_chinese_language_pack(tesseract_path)
                if not lang_ok and tessdata_path:
                    download_language_pack(tessdata_path)
                check_environment_variable()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n操作已取消")
        sys.exit(0)
    except Exception as e:
        print_error(f"发生错误: {e}")
        sys.exit(1)

