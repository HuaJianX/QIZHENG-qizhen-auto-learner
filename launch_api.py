#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
启动 FastAPI 服务器（不需要 GUI，仅用于 Web 控制）
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

if __name__ == "__main__":
    # 启动 API 服务器
    import uvicorn
    
    # 确保工作流控制器初始化
    from src.core.config_manager import ConfigManager
    from src.automation.workflow_controller import WorkflowController
    
    print("[API] 初始化工作流控制器...")
    config = ConfigManager()
    workflow = WorkflowController(config)
    workflow.initialize_components()
    print("[API] 工作流初始化完成")
    
    print("[API] 启动 FastAPI 服务器...")
    print("[API] 打开浏览器访问: http://127.0.0.1:8000/")
    
    uvicorn.run(
        "api.server:app",
        host="127.0.0.1",
        port=8000,
        reload=False,
        log_level="info"
    )
