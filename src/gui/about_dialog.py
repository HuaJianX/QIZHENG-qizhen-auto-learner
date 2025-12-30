# -*- coding: utf-8 -*-
"""
关于对话框
显示软件信息和版本
"""

import tkinter as tk
from tkinter import ttk
import webbrowser


class AboutDialog:
    """关于对话框类"""
    
    def __init__(self, parent):
        self.parent = parent
        
        # 创建对话框
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("关于启真网课自动化软件")
        self.dialog.geometry("400x500")
        self.dialog.resizable(False, False)
        
        # 使对话框模态
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # 居中显示
        self.dialog.geometry("+%d+%d" % (
            parent.winfo_rootx() + 50,
            parent.winfo_rooty() + 50
        ))
        
        self._create_widgets()
    
    def _create_widgets(self):
        """创建控件"""
        # 主框架
        main_frame = ttk.Frame(self.dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = ttk.Label(main_frame, text="启真网课自动化软件", 
                              font=("Arial", 16, "bold"))
        title_label.pack(pady=(0, 10))
        
        # 版本号
        version_label = ttk.Label(main_frame, text="版本 1.0.0",
                                font=("Arial", 12))
        version_label.pack(pady=(0, 20))
        
        # 描述
        description_text = """
一个智能的超星学习通自动化工具，
支持以下功能：

• 视频自动播放
• 智能答题系统
• 弹窗自动检测
• 章节测验处理
• 本地AI模型支持

采用先进的计算机视觉和人工智能技术，
为用户提供高效、智能的网课学习体验。
        """
        
        desc_label = ttk.Label(main_frame, text=description_text,
                             justify=tk.CENTER, wraplength=350)
        desc_label.pack(pady=(0, 20))
        
        # 技术栈
        tech_frame = ttk.LabelFrame(main_frame, text="技术栈", padding="10")
        tech_frame.pack(fill=tk.X, pady=(0, 20))
        
        tech_text = """
• Python 3.8+
• Selenium WebDriver
• OpenCV
• PyTesseract
• Transformers
• Tkinter
        """
        
        tech_label = ttk.Label(tech_frame, text=tech_text, justify=tk.LEFT)
        tech_label.pack()
        
        # 链接区域
        link_frame = ttk.Frame(main_frame)
        link_frame.pack(fill=tk.X, pady=(0, 20))
        
        # GitHub链接
        github_btn = ttk.Button(link_frame, text="GitHub项目",
                              command=self._open_github)
        github_btn.pack(pady=(0, 5))
        
        # 文档链接
        docs_btn = ttk.Button(link_frame, text="使用文档",
                            command=self._open_documentation)
        docs_btn.pack()
        
        # 版权信息
        copyright_label = ttk.Label(main_frame, text="© 2024 启真自动化软件团队",
                                  font=("Arial", 10))
        copyright_label.pack(pady=(0, 10))
        
        # 许可证
        license_label = ttk.Label(main_frame, text="开源协议: MIT License",
                                font=("Arial", 10))
        license_label.pack()
        
        # 关闭按钮
        close_btn = ttk.Button(main_frame, text="关闭", command=self.dialog.destroy)
        close_btn.pack(pady=(20, 0))
    
    def _open_github(self):
        """打开GitHub项目页面"""
        webbrowser.open("https://github.com/qizhen-auto-learner/qizhen")
    
    def _open_documentation(self):
        """打开文档页面"""
        webbrowser.open("https://qizhen-auto-learner.readthedocs.io")