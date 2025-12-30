#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
启真网课自动化软件 - 快速启动脚本
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 启动主程序
if __name__ == "__main__":
    from src.main import main
    main()
