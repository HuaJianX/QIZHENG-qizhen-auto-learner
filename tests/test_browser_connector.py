#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
浏览器连接器测试
测试浏览器连接和基本操作功能
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import time
import logging
from src.core.config_manager import ConfigManager, BrowserConfig
from src.automation.browser_connector import BrowserConnector


def test_browser_connection():
    """测试浏览器连接"""
    print("=== 浏览器连接器测试 ===")
    
    try:
        # 创建配置
        config = BrowserConfig(
            type="chrome",
            debug_port=9222,
            headless=False,
            window_size=[1920, 1080]
        )
        
        # 创建浏览器连接器
        browser = BrowserConnector(config)
        
        print("1. 测试浏览器连接...")
        success = browser.connect()
        
        if success:
            print("✓ 浏览器连接成功")
            
            # 测试导航
            print("\n2. 测试页面导航...")
            test_url = "https://www.example.com"
            nav_success = browser.navigate_to(test_url)
            
            if nav_success:
                print(f"✓ 成功导航到: {test_url}")
                print(f"  当前URL: {browser.get_current_url()}")
                print(f"  页面标题: {browser.get_page_title()}")
            else:
                print("✗ 页面导航失败")
            
            # 测试截图
            print("\n3. 测试屏幕截图...")
            screenshot_path = browser.take_screenshot("test_screenshot.png")
            if screenshot_path:
                print(f"✓ 截图已保存: {screenshot_path}")
            else:
                print("✗ 截图失败")
            
            # 测试JavaScript执行
            print("\n4. 测试JavaScript执行...")
            try:
                result = browser.execute_script("return document.title;")
                print(f"✓ JavaScript执行成功，页面标题: {result}")
            except Exception as e:
                print(f"✗ JavaScript执行失败: {e}")
            
            # 测试等待
            print("\n5. 测试页面加载等待...")
            is_loaded = browser.is_page_loaded(timeout=5)
            print(f"✓ 页面加载状态: {'已加载' if is_loaded else '未加载'}")
            
            # 断开连接
            print("\n6. 测试断开连接...")
            browser.disconnect()
            print("✓ 浏览器连接已断开")
            
            return True
            
        else:
            print("✗ 浏览器连接失败")
            return False
            
    except Exception as e:
        print(f"✗ 测试过程中出现错误: {e}")
        return False


def test_multiple_operations():
    """测试多个操作的组合"""
    print("\n=== 多操作组合测试 ===")
    
    try:
        config = BrowserConfig(type="chrome")
        browser = BrowserConnector(config)
        
        if not browser.connect():
            print("✗ 连接失败，跳过组合测试")
            return False
        
        # 测试1：导航 + 截图
        print("1. 测试导航+截图组合...")
        browser.navigate_to("https://www.python.org")
        time.sleep(2)
        screenshot = browser.take_screenshot()
        print(f"✓ 组合操作完成，截图: {screenshot is not None}")
        
        # 测试2：多个JavaScript操作
        print("\n2. 测试多个JavaScript操作...")
        title = browser.execute_script("return document.title;")
        url = browser.execute_script("return window.location.href;")
        print(f"✓ 标题: {title}")
        print(f"✓ URL: {url}")
        
        # 测试3：刷新页面
        print("\n3. 测试页面刷新...")
        current_title = browser.get_page_title()
        browser.refresh()
        time.sleep(2)
        new_title = browser.get_page_title()
        print(f"✓ 刷新前后标题一致: {current_title == new_title}")
        
        browser.disconnect()
        print("\n✓ 多操作组合测试完成")
        return True
        
    except Exception as e:
        print(f"✗ 组合测试失败: {e}")
        return False


def test_error_handling():
    """测试错误处理"""
    print("\n=== 错误处理测试 ===")
    
    try:
        config = BrowserConfig(type="chrome")
        browser = BrowserConnector(config)
        
        # 测试未连接时的操作
        print("1. 测试未连接时的导航...")
        try:
            browser.navigate_to("https://example.com")
            print("✗ 应该抛出异常但未抛出")
        except Exception as e:
            print(f"✓ 正确抛出异常: {type(e).__name__}")
        
        # 连接后测试
        if browser.connect():
            # 测试无效URL
            print("\n2. 测试无效URL导航...")
            result = browser.navigate_to("invalid-url")
            print(f"✓ 无效URL处理结果: {result}")
            
            # 测试超时
            print("\n3. 测试页面加载超时...")
            is_loaded = browser.is_page_loaded(timeout=1)
            print(f"✓ 超时测试结果: {is_loaded}")
            
            browser.disconnect()
        
        print("\n✓ 错误处理测试完成")
        return True
        
    except Exception as e:
        print(f"✗ 错误处理测试失败: {e}")
        return False


def main():
    """主测试函数"""
    print("启真网课自动化软件 - 浏览器连接器测试")
    print("=" * 50)
    
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    # 运行测试
    test_results = []
    
    # 基本连接测试
    result1 = test_browser_connection()
    test_results.append(("基本连接测试", result1))
    
    # 多操作组合测试
    result2 = test_multiple_operations()
    test_results.append(("多操作组合测试", result2))
    
    # 错误处理测试
    result3 = test_error_handling()
    test_results.append(("错误处理测试", result3))
    
    # 输出测试结果总结
    print("\n" + "=" * 50)
    print("测试结果总结:")
    print("=" * 50)
    
    all_passed = True
    for test_name, result in test_results:
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{test_name}: {status}")
        if not result:
            all_passed = False
    
    print("=" * 50)
    if all_passed:
        print("🎉 所有测试通过！浏览器连接器工作正常。")
    else:
        print("⚠️  部分测试失败，请检查配置和环境。")
    
    return all_passed


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)