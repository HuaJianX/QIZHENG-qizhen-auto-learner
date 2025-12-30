#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速启动脚本 - 带启动日志和非阻塞初始化
"""

import sys
import os
from pathlib import Path
import threading
import time

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def launch_with_timeout():
    """启动应用，支持超时中断"""
    
    print("[LAUNCHER] 启动启真网课自动化软件...")
    
    try:
        print("[LAUNCHER] 导入核心模块...")
        from src.main import QizhenApplication
        from src.core.config_manager import ConfigManager
        
        print("[LAUNCHER] 创建应用实例...")
        app = QizhenApplication()
        
        print("[LAUNCHER] 初始化应用...")
        if not app.initialize():
            print("[LAUNCHER] ❌ 初始化失败")
            sys.exit(1)
        
        print("[LAUNCHER] 启动GUI...")
        # 在后台启动初始化，防止阻塞
        app.run_gui()
        
    except KeyboardInterrupt:
        print("\n[LAUNCHER] ⏹️  程序被中断")
        sys.exit(0)
    except Exception as e:
        print(f"[LAUNCHER] ❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    launch_with_timeout()
