#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI模型下载脚本
支持从HuggingFace下载模型，并提供镜像源选项
"""

import os
import sys
import argparse
from pathlib import Path
import subprocess

# 可用的模型列表
AVAILABLE_MODELS = {
    "tiny": {
        "name": "Qwen/Qwen2-0.5B-Instruct",
        "size": "约1GB",
        "description": "超轻量级模型，适合低配置设备"
    },
    "small": {
        "name": "Qwen/Qwen-1.8B-Chat",
        "size": "约3.5GB",
        "description": "轻量级模型，平衡性能和资源占用"
    },
    "medium": {
        "name": "Qwen/Qwen-7B-Chat",
        "size": "约14GB",
        "description": "中等模型，效果更好但需要更多资源"
    }
}

def print_info(message):
    """打印信息"""
    print(f"[INFO] {message}")

def print_success(message):
    """打印成功信息"""
    print(f"[✓] {message}")

def print_error(message):
    """打印错误信息"""
    print(f"[✗] {message}")

def check_transformers():
    """检查transformers是否安装"""
    try:
        import transformers
        return True
    except ImportError:
        print_error("transformers未安装，请先运行: pip install transformers")
        return False

def download_model(model_name, cache_dir=None, use_mirror=False):
    """下载模型"""
    try:
        from transformers import AutoTokenizer, AutoModelForCausalLM
        
        if cache_dir:
            cache_path = Path(cache_dir).expanduser().resolve()
            cache_path.mkdir(parents=True, exist_ok=True)
            os.environ['TRANSFORMERS_CACHE'] = str(cache_path)
            os.environ['HF_HOME'] = str(cache_path)
        
        # 设置镜像源
        if use_mirror:
            # 使用HuggingFace镜像
            os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'
            print_info("使用HuggingFace镜像源: https://hf-mirror.com")
        
        print_info(f"开始下载模型: {model_name}")
        print_info("这可能需要几分钟到几十分钟，取决于网络速度...")
        
        # 下载tokenizer
        print_info("下载tokenizer...")
        tokenizer = AutoTokenizer.from_pretrained(
            model_name,
            trust_remote_code=True
        )
        print_success("Tokenizer下载完成")
        
        # 下载模型
        print_info("下载模型文件...")
        model = AutoModelForCausalLM.from_pretrained(
            model_name,
            trust_remote_code=True,
            torch_dtype="auto",
            device_map="auto"
        )
        print_success("模型下载完成")
        
        return True
        
    except Exception as e:
        print_error(f"下载模型失败: {e}")
        print_info("\n可能的解决方案:")
        print_info("1. 检查网络连接")
        print_info("2. 使用 --mirror 参数使用镜像源")
        print_info("3. 手动下载模型文件")
        return False

def list_models():
    """列出可用模型"""
    print("\n可用的AI模型:")
    print("-" * 60)
    for key, info in AVAILABLE_MODELS.items():
        print(f"\n{key.upper()}:")
        print(f"  模型名称: {info['name']}")
        print(f"  大小: {info['size']}")
        print(f"  说明: {info['description']}")
    print("-" * 60)

def main():
    parser = argparse.ArgumentParser(
        description="下载AI模型",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python download_model.py --model tiny
  python download_model.py --model small --mirror
  python download_model.py --list
        """
    )
    
    parser.add_argument(
        "--model",
        choices=list(AVAILABLE_MODELS.keys()),
        help="要下载的模型 (tiny/small/medium)"
    )
    
    parser.add_argument(
        "--model-name",
        type=str,
        help="直接指定模型名称（HuggingFace格式）"
    )
    
    parser.add_argument(
        "--cache-dir",
        type=str,
        default="./models",
        help="模型缓存目录（默认: ./models）"
    )
    
    parser.add_argument(
        "--mirror",
        action="store_true",
        help="使用HuggingFace镜像源加速下载"
    )
    
    parser.add_argument(
        "--list",
        action="store_true",
        help="列出所有可用模型"
    )
    
    args = parser.parse_args()
    
    if args.list:
        list_models()
        return
    
    if not check_transformers():
        sys.exit(1)
    
    # 确定要下载的模型
    if args.model_name:
        model_name = args.model_name
    elif args.model:
        model_name = AVAILABLE_MODELS[args.model]["name"]
        print(f"\n选择的模型: {model_name}")
        print(f"大小: {AVAILABLE_MODELS[args.model]['size']}")
    else:
        print_error("请指定要下载的模型")
        print_info("使用 --list 查看可用模型")
        print_info("使用 --model tiny/small/medium 下载模型")
        sys.exit(1)
    
    # 下载模型
    success = download_model(
        model_name,
        cache_dir=args.cache_dir,
        use_mirror=args.mirror
    )
    
    if success:
        print_success("\n模型下载完成！")
        print_info(f"模型已保存到: {Path(args.cache_dir).expanduser().resolve()}")
        print_info("现在可以运行程序了: python src/main.py")
    else:
        print_error("\n模型下载失败，请检查错误信息")
        sys.exit(1)

if __name__ == "__main__":
    main()

