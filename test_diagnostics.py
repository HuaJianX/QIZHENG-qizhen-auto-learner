#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Project diagnostic script"""

import sys
import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

print("=" * 70)
print("Qizhen Auto-Learner - Diagnostic Script")
print("=" * 70)
print()

# Test 1: Config loading
print("[1/5] Testing config loading...")
try:
    from src.core.config_manager import ConfigManager
    config = ConfigManager()
    print("[OK] Config loaded successfully")
    print(f"  - Browser type: {config.get_browser_config().type}")
except Exception as e:
    print(f"[FAIL] Config loading failed: {e}")
    sys.exit(1)
print()

# Test 2: Logging system
print("[2/5] Testing logging system...")
try:
    from src.core.logger_setup import setup_logging, get_logger
    logger = setup_logging(config.get_logging_config())
    logger.info("Logging system working")
    print(f"[OK] Logging system initialized")
    print(f"  - Log file: logs/qizhen.log")
except Exception as e:
    print(f"[FAIL] Logging initialization failed: {e}")
    sys.exit(1)
print()

# Test 3: OCR engine
print("[3/5] Testing OCR engine...")
try:
    from src.automation.ocr_engine import OCREngine
    ocr_config = config._raw_config.get('ocr', {})
    ocr = OCREngine(ocr_config)
    print(f"[OK] OCR engine initialized")
    print(f"  - Tesseract version: {ocr.tesseract_version}")
except Exception as e:
    print(f"[SKIP] OCR engine failed: {e}")
print()

# Test 4: AI model
print("[4/5] Testing AI model...")
try:
    from src.ai.qwen_local_model import QwenLocalModel
    print("  Initializing AI model...")
    ai_model = QwenLocalModel()
    print(f"[OK] AI model loaded")
    result = ai_model.generate(prompt="Q: 1+1=?\nA:", max_tokens=5, temperature=0.3)
    print(f"  Output: {result.text.strip()}")
except Exception as e:
    print(f"[SKIP] AI model failed: {e}")
print()

# Test 5: Browser connection
print("[5/5] Testing browser connection...")
try:
    from src.automation.browser_connector import BrowserConnector
    browser_config = config.get_browser_config()
    print(f"  Connecting to {browser_config.type}...")
    browser = BrowserConnector(browser_config)
    connected = browser.connect(timeout=20)
    if connected:
        print(f"[OK] Browser connected")
        print(f"  - Browser: {browser_config.type}")
        browser.quit()
    else:
        print(f"[FAIL] Browser connection failed")
except Exception as e:
    print(f"[FAIL] Browser error: {e}")
print()

print("=" * 70)
print("Diagnostic complete!")
print("=" * 70)
