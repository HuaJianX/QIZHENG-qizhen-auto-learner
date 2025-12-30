#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
启真网课自动化软件主程序
Qizhen Auto-Learner Main Application

作者: AI Assistant
版本: 1.0.0
"""

import sys
import os
import argparse
import logging
from pathlib import Path
from typing import Optional

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.core.config_manager import ConfigManager
from src.core.logger_setup import setup_logging
from src.core.exceptions import QizhenException
from src.gui.main_window import MainGUI
from src.automation.workflow_controller import WorkflowController, AutomationMode


class QizhenApplication:
    """主应用程序类"""
    
    def __init__(self):
        self.config_manager: Optional[ConfigManager] = None
        self.logger: Optional[logging.Logger] = None
        self.gui: Optional[MainGUI] = None
        self.workflow_controller: Optional[WorkflowController] = None
        self._running = False
    
    def initialize(self, config_path: Optional[str] = None) -> bool:
        """
        初始化应用程序
        
        Args:
            config_path: 配置文件路径
            
        Returns:
            bool: 初始化是否成功
        """
        try:
            # 1. 初始化配置管理器
            self.config_manager = ConfigManager(config_path)
            
            # 2. 设置日志系统
            self.logger = setup_logging(self.config_manager.get_logging_config())
            self.logger.info("启真网课自动化软件启动中...")
            
            # 3. 检查系统环境
            if not self._check_environment():
                return False
            
            # 4. 初始化工作流控制器
            self.workflow_controller = WorkflowController(self.config_manager)
            # 初始化所有组件
            if not self.workflow_controller.initialize_components():
                self.logger.error("工作流组件初始化失败")
                return False
            
            self.logger.info("应用程序初始化完成")
            return True
            
        except Exception as e:
            if self.logger:
                self.logger.error(f"初始化失败: {e}")
            else:
                print(f"初始化失败: {e}")
            return False
    
    def _check_environment(self) -> bool:
        """检查系统环境"""
        try:
            # 检查Python版本
            if sys.version_info < (3, 8):
                self.logger.error("需要Python 3.8或更高版本")
                return False
            
            # 检查必要的目录
            required_dirs = ['logs', 'models', 'cache', 'screenshots']
            for dir_name in required_dirs:
                dir_path = project_root / dir_name
                dir_path.mkdir(exist_ok=True)
                self.logger.debug(f"创建目录: {dir_path}")
            
            # 检查必要的依赖
            self._check_dependencies()
            
            return True
            
        except Exception as e:
            self.logger.error(f"环境检查失败: {e}")
            return False
    
    def _check_dependencies(self):
        """检查必要的依赖库"""
        missing_deps = []
        
        try:
            import selenium
        except ImportError:
            missing_deps.append("selenium")
        
        try:
            import cv2
        except ImportError:
            missing_deps.append("opencv-python")
        
        try:
            import pytesseract
        except ImportError:
            missing_deps.append("pytesseract")
        
        try:
            import transformers
        except ImportError:
            missing_deps.append("transformers")
        
        try:
            import yaml
        except ImportError:
            missing_deps.append("pyyaml")
        
        if missing_deps:
            self.logger.warning(f"缺少依赖库: {', '.join(missing_deps)}")
            self.logger.warning("请运行: pip install -r requirements.txt")
    
    def run_gui(self):
        """运行图形界面"""
        try:
            self.logger.info("启动图形界面...")
            self.gui = MainGUI(self.config_manager, self.workflow_controller)
            self.gui.run()
            
        except Exception as e:
            self.logger.error(f"GUI启动失败: {e}")
            raise
    
    def run_cli(self, args):
        """运行命令行模式"""
        try:
            self.logger.info("启动命令行模式...")
            
            if args.demo:
                self._run_demo_mode()
            elif args.test:
                self._run_test_mode()
            else:
                self._run_automation_mode(args)
                
        except Exception as e:
            self.logger.error(f"命令行模式运行失败: {e}")
            raise
    
    def _run_demo_mode(self):
        """运行演示模式"""
        self.logger.info("运行演示模式...")
        print("\n=== 启真网课自动化软件演示模式 ===")
        print("1. 浏览器连接测试")
        print("2. 视频状态监控测试")
        print("3. OCR识别测试")
        print("4. AI模型测试")
        print("5. 完整流程演示")
        print("====================================\n")
        
        # 这里可以添加具体的演示逻辑
        self.workflow_controller.run_demo()
    
    def _run_test_mode(self):
        """运行测试模式"""
        self.logger.info("运行测试模式...")
        print("\n=== 启真网课自动化软件测试模式 ===")
        
        # 运行各个模块的测试
        test_results = self.workflow_controller.run_tests()
        
        print("\n测试结果:")
        for module, result in test_results.items():
            status = "✓ 通过" if result else "✗ 失败"
            print(f"  {module}: {status}")
    
    def _run_automation_mode(self, args):
        """运行自动化模式"""
        self.logger.info("运行自动化模式...")
        
        # 检查必要参数
        if not args.url:
            print("错误: 自动化模式需要指定URL")
            print("使用 --url 参数指定学习通页面URL")
            return
        
        print(f"\n开始自动化处理: {args.url}")
        print("按 Ctrl+C 停止程序\n")
        
        try:
            # 检查登录
            if self.workflow_controller.login_manager:
                print("检查登录状态...")
                if not self.workflow_controller.login_manager.ensure_logged_in(
                    username=getattr(args, 'username', None),
                    password=getattr(args, 'password', None),
                    use_cookie=True,
                    manual_fallback=True
                ):
                    print("错误: 登录失败，无法继续自动化")
                    return
            
            self.workflow_controller.start_automation(
                target_url=args.url,
                mode=AutomationMode.FULL_AUTO,
                username=getattr(args, 'username', None),
                password=getattr(args, 'password', None),
                auto_login=False  # 已经在上面处理了
            )
        except KeyboardInterrupt:
            self.logger.info("用户中断程序")
            print("\n程序已停止")
    
    def shutdown(self):
        """关闭应用程序"""
        self.logger.info("关闭应用程序...")
        
        if self.workflow_controller:
            self.workflow_controller.stop_automation()
        
        if self.gui:
            self.gui.destroy()
        
        self.logger.info("应用程序已关闭")


def main():
    """主函数"""
    # 解析命令行参数
    parser = argparse.ArgumentParser(
        description="启真网课自动化软件 - 超星学习通自动化学习工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  %(prog)s                          # 启动GUI界面
  %(prog)s --cli --demo             # 运行演示模式
  %(prog)s --cli --test             # 运行测试模式
  %(prog)s --cli --url <URL>        # 自动化指定页面
  %(prog)s --config custom.yaml     # 使用自定义配置
        """
    )
    
    # 运行模式
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument("--gui", action="store_true", default=True,
                           help="运行图形界面模式 (默认)")
    mode_group.add_argument("--cli", action="store_true",
                           help="运行命令行模式")
    
    # CLI模式选项
    cli_group = parser.add_argument_group("命令行模式选项")
    cli_group.add_argument("--demo", action="store_true",
                          help="运行演示模式")
    cli_group.add_argument("--test", action="store_true",
                          help="运行测试模式")
    cli_group.add_argument("--url", type=str,
                          help="指定学习通页面URL")
    cli_group.add_argument("--duration", type=int, default=3600,
                          help="运行时长(秒), 默认3600秒")
    cli_group.add_argument("--username", type=str,
                          help="登录用户名（手机号或学号）")
    cli_group.add_argument("--password", type=str,
                          help="登录密码")
    
    # 通用选项
    parser.add_argument("--config", type=str,
                       help="指定配置文件路径")
    parser.add_argument("--version", action="version", version="%(prog)s 1.0.0")
    parser.add_argument("--verbose", "-v", action="store_true",
                       help="显示详细日志")
    
    args = parser.parse_args()
    
    # 创建应用程序实例
    app = QizhenApplication()
    
    try:
        # 初始化应用程序
        if not app.initialize(args.config):
            sys.exit(1)
        
        # 根据模式运行
        if args.cli:
            app.run_cli(args)
        else:
            app.run_gui()
            
    except KeyboardInterrupt:
        print("\n程序被用户中断")
    except Exception as e:
        print(f"程序运行时错误: {e}")
        if app.logger:
            app.logger.exception("运行时异常")
        sys.exit(1)
    finally:
        if app:
            app.shutdown()


if __name__ == "__main__":
    main()