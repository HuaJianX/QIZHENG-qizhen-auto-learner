#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
启动诊断脚本 - 用于定位卡死问题
"""

import sys
import time
from pathlib import Path
import threading

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def log(msg):
    """带时间戳的日志"""
    ts = time.strftime("%H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)

def timeout_handler(duration=30):
    """30秒超时警告"""
    time.sleep(duration)
    log("⚠️  已等待30秒，程序可能卡死，建议检查")

if __name__ == "__main__":
    log("开始启动诊断...")
    
    # 启动超时监视线程
    monitor = threading.Thread(target=timeout_handler, daemon=True)
    monitor.start()
    
    try:
        log("1. 初始化配置管理器...")
        from src.core.config_manager import ConfigManager
        config = ConfigManager()
        log("   ✓ 配置加载完成")
        
        log("2. 初始化日志系统...")
        from src.core.logger_setup import setup_logging
        logger = setup_logging(config.get_logging_config())
        log("   ✓ 日志系统就绪")
        
        log("3. 初始化工作流控制器（不初始化组件）...")
        from src.automation.workflow_controller import WorkflowController
        workflow = WorkflowController(config)
        log("   ✓ 工作流创建完成")
        
        log("4. 初始化浏览器...")
        from src.automation.browser_connector import BrowserConnector
        browser = BrowserConnector(config.get_browser_config())
        log("   准备连接浏览器...")
        if browser.connect():
            log("   ✓ 浏览器连接成功")
            browser.disconnect()
        else:
            log("   ✗ 浏览器连接失败")
        
        log("5. 加载AI模型...")
        from src.ai.qwen_local_model import QwenLocalModel
        model = QwenLocalModel(config.get_ai_config())
        log("   准备加载模型（这可能很慢）...")
        if model.load_model():
            log("   ✓ 模型加载完成")
        else:
            log("   ⚠️  模型加载失败，继续")
        
        log("\n✅ 所有组件加载完成，未发现卡死问题")
        
    except KeyboardInterrupt:
        log("\n⏹️  用户中断")
    except Exception as e:
        log(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
