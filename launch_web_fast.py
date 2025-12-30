#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速启动脚本 - 跳过 GUI 和重模型初始化，直接启动 Web 控制台
推荐用于当 GUI 启动缓慢时的临时方案
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

if __name__ == "__main__":
    print("=" * 60)
    print("启真网课自动化 - 快速 Web 启动")
    print("=" * 60)
    print()
    
    # 1. 初始化配置和日志
    print("[1/4] 初始化配置和日志系统...")
    from src.core.config_manager import ConfigManager
    from src.core.logger_setup import setup_logging
    
    config = ConfigManager()
    logger = setup_logging(config.get_logging_config())
    print("✓ 配置和日志就绪")
    print()
    
    # 2. 初始化工作流（跳过 AI 模型初始化）
    print("[2/4] 初始化工作流控制器...")
    from src.automation.workflow_controller import WorkflowController
    
    workflow = WorkflowController(config)
    try:
        # 初始化，但模型在后台异步加载（不阻塞）
        workflow.initialize_components()
        print("✓ 工作流初始化完成（AI 模型在后台加载）")
    except Exception as e:
        logger.error(f"工作流初始化失败: {e}")
        print(f"✗ 初始化失败: {e}")
        sys.exit(1)
    print()
    
    # 3. 启动 FastAPI 服务
    print("[3/4] 启动 FastAPI 服务器...")
    import uvicorn
    print()
    print("=" * 60)
    print("🚀 Web 控制台已启动！")
    print()
    print("  📱 打开浏览器访问:")
    print("     👉 http://127.0.0.1:8000/")
    print()
    print("  功能说明:")
    print("     • 二次元风格 Web UI")
    print("     • 实时日志流（SSE）")
    print("     • 多 URL 队列管理")
    print("     • 登录与自动化控制")
    print()
    print("=" * 60)
    print()
    
    # 启动服务器
    uvicorn.run(
        "api.server:app",
        host="127.0.0.1",
        port=8000,
        reload=False,
        log_level="info"
    )
