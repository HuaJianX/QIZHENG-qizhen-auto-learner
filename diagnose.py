#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
项目诊断脚本 - 检查所有核心功能是否可用
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

print("=" * 70)
print("启真网课自动化 - 功能诊断脚本")
print("=" * 70)
print()

# 测试 1: 配置加载
print("[1/5] 测试配置加载...")
try:
    from src.core.config_manager import ConfigManager
    config = ConfigManager()
    print(f"✓ 配置文件加载成功")
    print(f"  - 浏览器类型: {config.get_browser_config().type}")
except Exception as e:
    print(f"✗ 配置加载失败: {e}")
    sys.exit(1)
print()

# 测试 2: 日志系统
print("[2/5] 测试日志系统...")
try:
    from src.core.logger_setup import setup_logging, get_logger
    logger = setup_logging(config.get_logging_config())
    logger.info("日志系统正常")
    print(f"✓ 日志系统初始化成功")
    print(f"  - 日志文件: logs/qizhen.log")
except Exception as e:
    print(f"✗ 日志系统初始化失败: {e}")
    sys.exit(1)
print()

# 测试 3: OCR 引擎
print("[3/5] 测试 OCR 引擎...")
try:
    from src.automation.ocr_engine import OCREngine
    ocr_config = config._raw_config.get('ocr', {})
    ocr = OCREngine(ocr_config)
    print(f"✓ OCR 引擎初始化成功")
    print(f"  - Tesseract 版本: {ocr.tesseract_version}")
except Exception as e:
    print(f"✗ OCR 引擎初始化失败: {e}")
print()

# 测试 4: AI 模型
print("[4/5] 测试 AI 模型...")
try:
    from src.ai.qwen_local_model import QwenLocalModel
    print("  初始化 AI 模型（第一次运行会下载模型，可能需要几分钟）...")
    ai_model = QwenLocalModel()
    print(f"✓ AI 模型初始化成功")
    # 测试推理
    print("  测试简单推理...")
    result = ai_model.generate(prompt="1+1=", max_tokens=10, temperature=0.3)
    print(f"  模型输出: {result.text.strip()}")
except Exception as e:
    print(f"✗ AI 模型初始化失败: {e}")
    print(f"  这是可选的 - 答题功能可能受限")
print()

# 测试 5: 浏览器连接（需要谨慎）
print("[5/5] 测试浏览器连接...")
try:
    from src.automation.browser_connector import BrowserConnector
    browser_config = config.get_browser_config()
    print(f"  正在连接 {browser_config.type} 浏览器...")
    browser = BrowserConnector(browser_config)
    connected = browser.connect(timeout=20)
    if connected:
        print(f"✓ 浏览器连接成功")
        print(f"  - 浏览器类型: {browser_config.type}")
        print(f"  - 当前URL: {browser.get_current_url()}")
        browser.quit()
    else:
        print(f"✗ 浏览器连接失败")
        print(f"  提示: 确保已安装对应浏览器（Chrome/Edge/Firefox）")
except Exception as e:
    print(f"✗ 浏览器测试异常: {e}")
    import traceback
    traceback.print_exc()
print()

print("=" * 70)
print("诊断完成！")
print("=" * 70)
