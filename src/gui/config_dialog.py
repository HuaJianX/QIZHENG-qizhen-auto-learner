# -*- coding: utf-8 -*-
"""
配置对话框
提供详细的配置管理界面
"""

import tkinter as tk
from tkinter import ttk


class ConfigDialog:
    """配置对话框类"""
    
    def __init__(self, parent, config_manager):
        self.parent = parent
        self.config = config_manager
        
        # 创建对话框窗口
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("配置管理")
        self.dialog.geometry("600x500")
        self.dialog.resizable(True, True)
        
        # 使对话框模态
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        self._create_widgets()
        self._load_current_config()
    
    def _create_widgets(self):
        """创建控件"""
        # 创建Notebook
        notebook = ttk.Notebook(self.dialog)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 浏览器配置页面
        browser_frame = ttk.Frame(notebook)
        notebook.add(browser_frame, text="浏览器")
        self._create_browser_config(browser_frame)
        
        # AI配置页面
        ai_frame = ttk.Frame(notebook)
        notebook.add(ai_frame, text="AI模型")
        self._create_ai_config(ai_frame)
        
        # 监控配置页面
        monitor_frame = ttk.Frame(notebook)
        notebook.add(monitor_frame, text="监控")
        self._create_monitor_config(monitor_frame)
        
        # 按钮区域
        button_frame = ttk.Frame(self.dialog)
        button_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        
        ttk.Button(button_frame, text="保存", command=self._save_config).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(button_frame, text="取消", command=self._cancel).pack(side=tk.RIGHT)
    
    def _create_browser_config(self, parent):
        """创建浏览器配置控件"""
        # 浏览器类型
        ttk.Label(parent, text="浏览器类型:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        self.browser_type_var = tk.StringVar()
        browser_combo = ttk.Combobox(parent, textvariable=self.browser_type_var,
                                   values=["chrome", "edge", "firefox"])
        browser_combo.grid(row=0, column=1, sticky=tk.EW, padx=5, pady=5)
        
        # 调试端口
        ttk.Label(parent, text="调试端口:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        self.debug_port_var = tk.IntVar()
        ttk.Entry(parent, textvariable=self.debug_port_var).grid(row=1, column=1, sticky=tk.EW, padx=5, pady=5)
        
        # 无头模式
        self.headless_var = tk.BooleanVar()
        ttk.Checkbutton(parent, text="无头模式", variable=self.headless_var).grid(row=2, column=0, columnspan=2, sticky=tk.W, padx=5, pady=5)
        
        parent.columnconfigure(1, weight=1)
    
    def _create_ai_config(self, parent):
        """创建AI配置控件"""
        # 模型名称
        ttk.Label(parent, text="模型名称:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        self.model_name_var = tk.StringVar()
        ttk.Entry(parent, textvariable=self.model_name_var, width=40).grid(row=0, column=1, sticky=tk.EW, padx=5, pady=5)
        
        # 设备选择
        ttk.Label(parent, text="运行设备:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        self.device_var = tk.StringVar()
        device_combo = ttk.Combobox(parent, textvariable=self.device_var,
                                  values=["auto", "cuda", "cpu"])
        device_combo.grid(row=1, column=1, sticky=tk.EW, padx=5, pady=5)
        
        # 量化选项
        self.quantization_var = tk.BooleanVar()
        ttk.Checkbutton(parent, text="使用量化", variable=self.quantization_var).grid(row=2, column=0, columnspan=2, sticky=tk.W, padx=5, pady=5)
        
        parent.columnconfigure(1, weight=1)
    
    def _create_monitor_config(self, parent):
        """创建监控配置控件"""
        # 检查间隔
        ttk.Label(parent, text="检查间隔(秒):").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        self.check_interval_var = tk.DoubleVar()
        ttk.Entry(parent, textvariable=self.check_interval_var).grid(row=0, column=1, sticky=tk.EW, padx=5, pady=5)
        
        # 视频轮询间隔
        ttk.Label(parent, text="视频轮询间隔(秒):").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        self.video_poll_var = tk.DoubleVar()
        ttk.Entry(parent, textvariable=self.video_poll_var).grid(row=1, column=1, sticky=tk.EW, padx=5, pady=5)
        
        # 弹窗检测间隔
        ttk.Label(parent, text="弹窗检测间隔(秒):").grid(row=2, column=0, sticky=tk.W, padx=5, pady=5)
        self.popup_check_var = tk.DoubleVar()
        ttk.Entry(parent, textvariable=self.popup_check_var).grid(row=2, column=1, sticky=tk.EW, padx=5, pady=5)
        
        parent.columnconfigure(1, weight=1)
    
    def _load_current_config(self):
        """加载当前配置"""
        try:
            # 浏览器配置
            browser_config = self.config.get_browser_config()
            self.browser_type_var.set(browser_config.type)
            self.debug_port_var.set(browser_config.debug_port)
            self.headless_var.set(browser_config.headless)
            
            # AI配置
            ai_config = self.config.get_ai_config()
            self.model_name_var.set(ai_config.model_name)
            self.device_var.set(ai_config.device)
            self.quantization_var.set(ai_config.use_quantization)
            
            # 监控配置
            monitor_config = self.config.get_monitoring_config()
            self.check_interval_var.set(monitor_config.check_interval)
            self.video_poll_var.set(monitor_config.video_poll_interval)
            self.popup_check_var.set(monitor_config.popup_check_interval)
            
        except Exception as e:
            print(f"加载配置失败: {e}")
    
    def _save_config(self):
        """保存配置"""
        try:
            # 更新浏览器配置
            self.config.set_config_value("browser.type", self.browser_type_var.get())
            self.config.set_config_value("browser.debug_port", self.debug_port_var.get())
            self.config.set_config_value("browser.headless", self.headless_var.get())
            
            # 更新AI配置
            self.config.set_config_value("ai.model_name", self.model_name_var.get())
            self.config.set_config_value("ai.device", self.device_var.get())
            self.config.set_config_value("ai.use_quantization", self.quantization_var.get())
            
            # 更新监控配置
            self.config.set_config_value("monitoring.check_interval", self.check_interval_var.get())
            self.config.set_config_value("monitoring.video_poll_interval", self.video_poll_var.get())
            self.config.set_config_value("monitoring.popup_check_interval", self.popup_check_var.get())
            
            # 保存到文件
            if self.config.save_config():
                self.dialog.destroy()
            else:
                print("保存配置失败")
                
        except Exception as e:
            print(f"保存配置失败: {e}")
    
    def _cancel(self):
        """取消"""
        self.dialog.destroy()