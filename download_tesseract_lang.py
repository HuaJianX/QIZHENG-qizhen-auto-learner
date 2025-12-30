#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
下载Tesseract OCR中文语言包
"""

import urllib.request
from pathlib import Path
import sys

def download_language_pack():
    """下载中文语言包"""
    print("=" * 60)
    print("Tesseract OCR 中文语言包下载工具")
    print("=" * 60)
    print()
    
    # Tesseract安装路径
    tesseract_paths = [
        Path(r"C:\Program Files\Tesseract-OCR\tessdata"),
        Path(r"C:\Program Files (x86)\Tesseract-OCR\tessdata"),
    ]
    
    tessdata_path = None
    for path in tesseract_paths:
        if path.exists():
            tessdata_path = path
            print(f"[OK] 找到tessdata目录: {tessdata_path}")
            break
    
    if not tessdata_path:
        print("[X] 未找到tessdata目录，请手动指定路径")
        manual_path = input("请输入tessdata目录路径（或按Enter跳过）: ").strip()
        if manual_path:
            tessdata_path = Path(manual_path)
        else:
            print("[!] 已取消下载")
            return False
    
    # 语言包URL
    language_packs = {
        "chi_sim.traineddata": "https://github.com/tesseract-ocr/tessdata/raw/main/chi_sim.traineddata",
    }
    
    print()
    print("开始下载中文语言包...")
    print("-" * 60)
    
    for filename, url in language_packs.items():
        file_path = tessdata_path / filename
        
        if file_path.exists():
            print(f"[!] {filename} 已存在，跳过下载")
            continue
        
        print(f"[*] 正在下载 {filename}...")
        print(f"    来源: {url}")
        print(f"    保存到: {file_path}")
        
        try:
            def show_progress(block_num, block_size, total_size):
                downloaded = block_num * block_size
                percent = min(downloaded * 100 / total_size, 100)
                print(f"\r    进度: {percent:.1f}%", end='', flush=True)
            
            urllib.request.urlretrieve(url, file_path, show_progress)
            print()
            print(f"[OK] {filename} 下载完成！")
            print(f"     文件大小: {file_path.stat().st_size / 1024 / 1024:.2f} MB")
            
        except PermissionError:
            print()
            print(f"[!] 权限不足，无法直接写入 {file_path}")
            print()
            print("解决方案：")
            print("1. 使用管理员权限运行此脚本")
            print("   右键点击命令提示符 -> 以管理员身份运行")
            print("   然后运行: python download_tesseract_lang.py")
            print()
            print("2. 手动下载（推荐）：")
            print(f"   - 下载地址: {url}")
            print(f"   - 保存位置: {file_path}")
            print("   - 下载后，将文件复制到上述位置（需要管理员权限）")
            print()
            
            # 尝试下载到临时目录
            import tempfile
            temp_dir = Path(tempfile.gettempdir())
            temp_file = temp_dir / filename
            print(f"[*] 尝试下载到临时目录: {temp_file}")
            try:
                urllib.request.urlretrieve(url, temp_file)
                print(f"[OK] 已下载到临时目录: {temp_file}")
                print(f"     请手动复制到: {file_path}")
                print(f"     需要管理员权限才能复制到 Program Files")
                return True
            except Exception as e2:
                print(f"[X] 下载到临时目录也失败: {e2}")
                return False
            
        except Exception as e:
            print()
            print(f"[X] 下载 {filename} 失败: {e}")
            print(f"    请手动下载: {url}")
            print(f"    保存到: {file_path}")
            return False
    
    print()
    print("=" * 60)
    print("[OK] 中文语言包安装完成！")
    print("=" * 60)
    print()
    print("验证安装:")
    print("  运行命令: tesseract --list-langs")
    print("  应该能看到 'chi_sim' 和 'eng'")
    print()
    
    return True

if __name__ == "__main__":
    try:
        success = download_language_pack()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n[!] 下载已取消")
        sys.exit(1)
    except Exception as e:
        print(f"\n[X] 发生错误: {e}")
        sys.exit(1)

