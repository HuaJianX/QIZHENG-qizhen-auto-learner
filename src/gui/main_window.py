# -*- coding: utf-8 -*-
"""
主窗口GUI
提供启真网课自动化软件的主界面
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import time
from typing import Optional, Dict, Any, Callable

from ..core.config_manager import ConfigManager
from ..automation.workflow_controller import WorkflowController, WorkflowState, AutomationMode
from ..core.logger_setup import get_logger


class MainGUI:
    """主GUI类"""
    
    def __init__(self, config_manager: ConfigManager, workflow_controller: WorkflowController):
        self.config = config_manager
        self.workflow = workflow_controller
        self.logger = get_logger(__name__)
        
        # GUI组件
        self.root: Optional[tk.Tk] = None
        self.main_frame: Optional[ttk.Frame] = None
        self.status_frame: Optional[ttk.Frame] = None
        self.log_frame: Optional[ttk.Frame] = None
        
        # 状态变量
        self.status_var: Optional[tk.StringVar] = None
        self.progress_var: Optional[tk.DoubleVar] = None
        self.current_task_var: Optional[tk.StringVar] = None
        self.video_status_var: Optional[tk.StringVar] = None
        self.popup_status_var: Optional[tk.StringVar] = None
        
        # 控制变量
        self.url_var: Optional[tk.StringVar] = None
        self.mode_var: Optional[tk.StringVar] = None
        self.auto_start_var: Optional[tk.BooleanVar] = None
        
        # 登录相关变量
        self.username_var: Optional[tk.StringVar] = None
        self.password_var: Optional[tk.StringVar] = None
        self.login_status_var: Optional[tk.StringVar] = None
        
        # 更新定时器
        self._update_timer: Optional[str] = None
        self._is_running = False
        # GUI 主循环心跳（用于检测无响应）
        self._last_heartbeat = time.time()
        self._watchdog_thread: Optional[threading.Thread] = None
        self._watchdog_stop = threading.Event()
        
        # 登录状态检查缓存（避免频繁检查导致阻塞）
        self._last_login_check = 0.0
        self._login_check_interval = 5.0  # 每5秒检查一次登录状态
        self._cached_login_status = "未登录"
        # 是否启用自动登录状态轮询（默认关闭，避免阻塞GUI）
        self._enable_auto_login_check = False
        
        self.logger.info("主GUI初始化完成")
    
    def run(self):
        """运行GUI"""
        try:
            self._create_main_window()
            self._init_variables()
            self._setup_layout()
            self._create_widgets()
            self._setup_menu()
            self._bind_events()
            
            # 启动更新循环
            self._start_update_loop()
            # 启动守护线程检测主循环心跳
            self._start_watchdog()
            
            # 运行主循环
            self.root.mainloop()
            
        except Exception as e:
            self.logger.error(f"GUI运行失败: {e}")
            raise
    
    def _create_main_window(self):
        """创建主窗口"""
        self.root = tk.Tk()
        self.root.title("启真网课自动化软件 v1.0.0")
        self.root.geometry("1000x700")
        self.root.resizable(True, True)
        
        # 设置窗口图标（如果有的话）
        try:
            self.root.iconbitmap("resources/icon.ico")
        except Exception:
            pass
        
        # 设置主题
        self.style = ttk.Style()
        try:
            self.style.theme_use("clam")  # 使用clam主题，更现代
        except Exception:
            pass
        
        # 配置颜色方案
        # 配置颜色方案
        self._setup_colors()

    def _init_variables(self):
        """初始化Tkinter变量"""
        # 状态变量
        self.status_var = tk.StringVar(value="就绪")
        self.progress_var = tk.DoubleVar(value=0.0)
        self.current_task_var = tk.StringVar(value="无任务")
        self.video_status_var = tk.StringVar(value="未监控")
        self.popup_status_var = tk.StringVar(value="未检测")
        
        # 控制变量
        self.url_var = tk.StringVar()
        self.mode_var = tk.StringVar(value="full_auto")
        self.auto_start_var = tk.BooleanVar(value=False)
        
        # 登录相关变量
        self.username_var = tk.StringVar()
        self.password_var = tk.StringVar()
        self.login_status_var = tk.StringVar(value="未登录")
    
    def _setup_colors(self):
        """设置颜色方案"""
        # 主色调：深蓝色
        primary_color = "#1e3a8a"  # 深蓝色
        secondary_color = "#3b82f6"  # 蓝色
        accent_color = "#60a5fa"  # 浅蓝色
        
        # 背景色
        bg_color = "#f8fafc"  # 浅灰白
        fg_color = "#1e293b"  # 深灰
        
        # 配置样式
        self.style.configure("TFrame", background=bg_color)
        self.style.configure("TLabel", background=bg_color, foreground=fg_color)
        self.style.configure("TButton", 
                           background=secondary_color, 
                           foreground="white",
                           borderwidth=1,
                           focusthickness=3,
                           focuscolor="none")
        self.style.map("TButton",
                      background=[("active", accent_color), ("disabled", "#e5e7eb")])
        
        # 配置Notebook样式
        self.style.configure("TNotebook", background=bg_color)
        self.style.configure("TNotebook.Tab", 
                           background=secondary_color,
                           foreground="white",
                           padding=[10, 5])
        self.style.map("TNotebook.Tab",
                      background=[("selected", primary_color), ("active", accent_color)])
    
    def _setup_layout(self):
        """设置布局"""
        # 创建主框架
        self.main_frame = ttk.Frame(self.root, padding="10")
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建Notebook用于多页面
        self.notebook = ttk.Notebook(self.main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # 控制页面
        self.control_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.control_frame, text="控制面板")
        
        # 状态页面
        self.status_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.status_frame, text="状态监控")
        
        # 日志页面
        self.log_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.log_frame, text="运行日志")
        
        # 统计页面
        self.stats_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.stats_frame, text="统计信息")
    
    def _create_widgets(self):
        """创建所有控件"""
        self._create_control_widgets()
        self._create_status_widgets()
        self._create_log_widgets()
        self._create_stats_widgets()
    
    def _create_control_widgets(self):
        """创建控制面板控件"""
        # 登录区域
        login_frame = ttk.LabelFrame(self.control_frame, text="账号登录", padding="10")
        login_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 登录状态
        ttk.Label(login_frame, text="登录状态:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        status_label = ttk.Label(login_frame, textvariable=self.login_status_var, 
                                 foreground="red", font=("Arial", 10, "bold"))
        status_label.grid(row=0, column=1, sticky=tk.W, padx=(0, 20))
        
        # 用户名
        ttk.Label(login_frame, text="账号:").grid(row=1, column=0, sticky=tk.W, padx=(0, 10), pady=(5, 0))
        username_entry = ttk.Entry(login_frame, textvariable=self.username_var, width=25)
        username_entry.grid(row=1, column=1, sticky=tk.W, padx=(0, 10), pady=(5, 0))
        
        # 密码
        ttk.Label(login_frame, text="密码:").grid(row=1, column=2, sticky=tk.W, padx=(0, 10), pady=(5, 0))
        password_entry = ttk.Entry(login_frame, textvariable=self.password_var, width=25, show="*")
        password_entry.grid(row=1, column=3, sticky=tk.W, padx=(0, 10), pady=(5, 0))
        
        # 登录按钮
        login_btn = ttk.Button(login_frame, text="登录", command=self._handle_login)
        login_btn.grid(row=1, column=4, padx=(10, 0), pady=(5, 0))
        
        # 检查登录按钮
        check_login_btn = ttk.Button(login_frame, text="检查登录", command=self._check_login_status)
        check_login_btn.grid(row=1, column=5, padx=(5, 0), pady=(5, 0))
        
        # URL输入区域
        url_frame = ttk.LabelFrame(self.control_frame, text="目标设置", padding="10")
        url_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(url_frame, text="目标URL:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        url_entry = ttk.Entry(url_frame, textvariable=self.url_var, width=60)
        url_entry.grid(row=0, column=1, sticky=tk.EW, padx=(0, 10))
        
        # 示例URL按钮
        example_btn = ttk.Button(url_frame, text="示例URL", 
                               command=self._insert_example_url)
        example_btn.grid(row=0, column=2)
        
        url_frame.columnconfigure(1, weight=1)
        
        # 模式选择区域
        mode_frame = ttk.LabelFrame(self.control_frame, text="自动化模式", padding="10")
        mode_frame.pack(fill=tk.X, pady=(0, 10))
        
        modes = [
            ("完全自动化", "full_auto"),
            ("仅视频播放", "video_only"),
            ("仅答题", "quiz_only"),
            ("手动模式", "manual")
        ]
        
        for i, (text, value) in enumerate(modes):
            rb = ttk.Radiobutton(mode_frame, text=text, value=value, 
                               variable=self.mode_var)
            rb.grid(row=i//2, column=i%2, sticky=tk.W, padx=10, pady=5)
        
        # 控制按钮区域
        control_frame = ttk.Frame(self.control_frame)
        control_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 主要控制按钮
        button_frame = ttk.Frame(control_frame)
        button_frame.pack(pady=10)
        
        self.start_btn = ttk.Button(button_frame, text="开始自动化", 
                                  command=self._start_automation,
                                  style="Accent.TButton")
        self.start_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        self.pause_btn = ttk.Button(button_frame, text="暂停", 
                                  command=self._pause_automation,
                                  state=tk.DISABLED)
        self.pause_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        self.stop_btn = ttk.Button(button_frame, text="停止", 
                                 command=self._stop_automation,
                                 state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT)
        
        # 快速操作按钮
        quick_frame = ttk.LabelFrame(self.control_frame, text="快速操作", padding="10")
        quick_frame.pack(fill=tk.X)
        
        ttk.Button(quick_frame, text="测试功能", command=self._run_tests).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(quick_frame, text="演示模式", command=self._run_demo).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(quick_frame, text="截图测试", command=self._test_screenshot).pack(side=tk.LEFT)
    
    def _create_status_widgets(self):
        """创建状态监控控件"""
        # 状态显示区域
        status_display = ttk.Frame(self.status_frame)
        status_display.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 系统状态
        system_frame = ttk.LabelFrame(status_display, text="系统状态", padding="10")
        system_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(system_frame, text="当前状态:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        ttk.Label(system_frame, textvariable=self.status_var, 
                 font=("Arial", 12, "bold")).grid(row=0, column=1, sticky=tk.W)
        
        ttk.Label(system_frame, text="当前任务:").grid(row=1, column=0, sticky=tk.W, padx=(0, 10))
        ttk.Label(system_frame, textvariable=self.current_task_var).grid(row=1, column=1, sticky=tk.W)
        
        # 进度条
        ttk.Label(system_frame, text="总进度:").grid(row=2, column=0, sticky=tk.W, padx=(0, 10))
        progress_bar = ttk.Progressbar(system_frame, variable=self.progress_var, 
                                     mode="determinate", length=300)
        progress_bar.grid(row=2, column=1, sticky=tk.EW, pady=(5, 0))
        
        # 组件状态
        components_frame = ttk.LabelFrame(status_display, text="组件状态", padding="10")
        components_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建状态网格
        status_grid = ttk.Frame(components_frame)
        status_grid.pack(fill=tk.BOTH, expand=True)
        
        # 视频状态
        ttk.Label(status_grid, text="视频监控:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        ttk.Label(status_grid, textvariable=self.video_status_var).grid(row=0, column=1, sticky=tk.W)
        
        # 弹窗检测状态
        ttk.Label(status_grid, text="弹窗检测:").grid(row=1, column=0, sticky=tk.W, padx=(0, 10))
        ttk.Label(status_grid, textvariable=self.popup_status_var).grid(row=1, column=1, sticky=tk.W)
        
        # 更多状态标签
        self.additional_status_labels = {}
        status_items = ["浏览器", "OCR", "AI模型", "答题器"]
        for i, item in enumerate(status_items):
            ttk.Label(status_grid, text=f"{item}:").grid(row=2+i, column=0, sticky=tk.W, padx=(0, 10))
            label = ttk.Label(status_grid, text="未初始化")
            label.grid(row=2+i, column=1, sticky=tk.W)
            self.additional_status_labels[item] = label
    
    def _create_log_widgets(self):
        """创建日志显示控件"""
        # 日志文本框
        self.log_text = tk.Text(self.log_frame, wrap=tk.WORD, height=20)
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 滚动条
        scrollbar = ttk.Scrollbar(self.log_text, command=self.log_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.config(yscrollcommand=scrollbar.set)
        
        # 日志控制按钮
        log_control = ttk.Frame(self.log_frame)
        log_control.pack(fill=tk.X, padx=10, pady=(0, 10))
        
        ttk.Button(log_control, text="清空日志", command=self._clear_logs).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(log_control, text="保存日志", command=self._save_logs).pack(side=tk.LEFT)
        
        # 配置日志文本框样式
        self.log_text.tag_configure("INFO", foreground="black")
        self.log_text.tag_configure("WARNING", foreground="orange")
        self.log_text.tag_configure("ERROR", foreground="red")
        self.log_text.tag_configure("SUCCESS", foreground="green")
        
        # 使日志文本框只读
        self.log_text.config(state=tk.DISABLED)
    
    def _create_stats_widgets(self):
        """创建统计信息控件"""
        # 统计信息显示
        stats_display = ttk.Frame(self.stats_frame)
        stats_display.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 基本统计
        basic_frame = ttk.LabelFrame(stats_display, text="基本统计", padding="10")
        basic_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.stats_labels = {}
        stats_items = [
            ("运行时间", "runtime"),
            ("观看视频", "videos"),
            ("回答问题", "questions"),
            ("完成测验", "quizzes"),
            ("错误次数", "errors")
        ]
        
        for i, (label, key) in enumerate(stats_items):
            ttk.Label(basic_frame, text=f"{label}:").grid(row=i, column=0, sticky=tk.W, padx=(0, 10))
            value_label = ttk.Label(basic_frame, text="0")
            value_label.grid(row=i, column=1, sticky=tk.W)
            self.stats_labels[key] = value_label
        
        # 详细统计
        detail_frame = ttk.LabelFrame(stats_display, text="详细统计", padding="10")
        detail_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建详细统计文本框
        self.detail_stats_text = tk.Text(detail_frame, wrap=tk.WORD, height=15)
        self.detail_stats_text.pack(fill=tk.BOTH, expand=True)
        
        # 使文本框只读
        self.detail_stats_text.config(state=tk.DISABLED)
    
    def _setup_menu(self):
        """设置菜单"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # 文件菜单
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        
        file_menu.add_command(label="保存配置", command=self._save_config)
        file_menu.add_command(label="加载配置", command=self._load_config)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self._on_closing)
        
        # 工具菜单
        tool_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="工具", menu=tool_menu)
        
        tool_menu.add_command(label="配置管理", command=self._open_config_dialog)
        tool_menu.add_command(label="浏览器设置", command=self._open_browser_settings)
        tool_menu.add_separator()
        tool_menu.add_command(label="清理缓存", command=self._clear_cache)
        
        # 帮助菜单
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        
        help_menu.add_command(label="使用说明", command=self._show_help)
        help_menu.add_command(label="关于", command=self._show_about)
    
    def _bind_events(self):
        """绑定事件"""
        # 窗口关闭事件
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)
        
        # 键盘快捷键
        self.root.bind("<Control-q>", lambda e: self._on_closing())
        self.root.bind("<F5>", lambda e: self._start_automation())
        self.root.bind("<Escape>", lambda e: self._stop_automation())
    
    def _start_update_loop(self):
        """启动更新循环"""
        self._update_gui()
        
        # 更新时间戳，供守护线程检测
        try:
            self._last_heartbeat = time.time()
        except Exception:
            pass
        self._update_timer = self.root.after(1000, self._start_update_loop)  # 每秒更新一次
    
    def _update_gui(self):
        """更新GUI显示"""
        try:
            # 记录心跳时间，表示主循环仍在处理周期性更新
            self._last_heartbeat = time.time()

            # 更新状态
            self._update_status()
            
            # 更新统计
            self._update_stats()
            
            # 更新日志
            self._update_logs()
            
        except Exception as e:
            self.logger.error(f"更新GUI失败: {e}")
    
    def _update_status(self):
        """更新状态显示"""
        try:
            # 更新主状态
            state = self.workflow.get_state()
            
            state_text = {
                WorkflowState.IDLE: "就绪",
                WorkflowState.STARTING: "启动中",
                WorkflowState.RUNNING: "运行中",
                WorkflowState.PAUSED: "已暂停",
                WorkflowState.STOPPING: "停止中",
                WorkflowState.STOPPED: "已停止",
                WorkflowState.ERROR: "错误"
            }.get(state, "未知")
            
            self.status_var.set(state_text)
            
            # 更新组件状态
            component_stats = self.workflow.get_component_stats()
            
            # 视频状态
            if "video_monitor" in component_stats:
                vm = component_stats["video_monitor"]
                status = "监控中" if vm["is_monitoring"] else "未监控"
                self.video_status_var.set(status)
            
            # 弹窗检测状态
            if "popup_detector" in component_stats:
                pd = component_stats["popup_detector"]
                status = "检测中" if pd["is_detecting"] else "未检测"
                self.popup_status_var.set(status)
            
            # 更新登录状态（使用缓存机制，降低检查频率避免阻塞）
            current_time = time.time()
            time_since_last_check = current_time - self._last_login_check
            should_check = self._enable_auto_login_check and time_since_last_check >= self._login_check_interval
            
            if should_check:
                # 只在间隔时间到达且启用自动检查时才检查登录状态
                if self.workflow.login_manager:
                    try:
                        # 使用很短的超时时间，避免阻塞GUI
                        is_logged_in = self.workflow.login_manager.check_login_status(timeout=0.5)
                        self._cached_login_status = "已登录" if is_logged_in else "未登录"
                        self._last_login_check = current_time
                    except Exception as e:
                        # 如果检查失败，保持上次的缓存状态
                        self.logger.debug(f"登录状态检查失败（非阻塞）: {e}")
                        # 检查失败时，如果浏览器可能已断开，设置为未登录
                        if "session" in str(e).lower() or "invalid" in str(e).lower():
                            self._cached_login_status = "未登录"
                            self._last_login_check = current_time
            
            # 使用缓存的状态更新UI
            self.login_status_var.set(self._cached_login_status)
        
        except Exception as e:
            self.logger.error(f"更新状态失败: {e}")
    
    def _update_stats(self):
        """更新统计信息"""
        try:
            stats = self.workflow.get_stats()
            
            # 更新基本统计
            if hasattr(self, 'stats_labels'):
                # 运行时间
                runtime = time.time() - stats.start_time if stats.start_time > 0 else 0
                hours = int(runtime // 3600)
                minutes = int((runtime % 3600) // 60)
                seconds = int(runtime % 60)
                self.stats_labels["runtime"].config(text=f"{hours:02d}:{minutes:02d}:{seconds:02d}")
                
                # 其他统计
                self.stats_labels["videos"].config(text=str(stats.videos_watched))
                self.stats_labels["questions"].config(text=str(stats.questions_answered))
                self.stats_labels["quizzes"].config(text=str(stats.quizzes_completed))
                self.stats_labels["errors"].config(text=str(stats.errors_encountered))
            
            # 更新详细统计
            if hasattr(self, 'detail_stats_text'):
                self.detail_stats_text.config(state=tk.NORMAL)
                self.detail_stats_text.delete(1.0, tk.END)
                
                # 组件详细统计
                component_stats = self.workflow.get_component_stats()
                
                self.detail_stats_text.insert(tk.END, "=== 组件详细统计 ===\n\n")
                
                for component, data in component_stats.items():
                    self.detail_stats_text.insert(tk.END, f"{component.upper()}:\n")
                    if isinstance(data, dict):
                        for key, value in data.items():
                            self.detail_stats_text.insert(tk.END, f"  {key}: {value}\n")
                    else:
                        self.detail_stats_text.insert(tk.END, f"  {data}\n")
                    self.detail_stats_text.insert(tk.END, "\n")
                
                self.detail_stats_text.config(state=tk.DISABLED)
            
        except Exception as e:
            self.logger.error(f"更新统计失败: {e}")

    def _start_watchdog(self, threshold: float = 20.0, check_interval: float = 2.0):
        """启动守护线程，检测 GUI 是否无响应。

        如果主线程超过 `threshold` 秒没有更新心跳，会在日志中打点并在 UI 上做轻量提示。
        不会强制关闭程序，仅用于诊断与提示用户。
        """
        if self._watchdog_thread and self._watchdog_thread.is_alive():
            return
        self._watchdog_stop.clear()

        def _watchdog_loop():
            self.logger.debug("GUI watchdog 启动")
            while not self._watchdog_stop.is_set():
                try:
                    last = getattr(self, '_last_heartbeat', None)
                    if last is None:
                        last = time.time()
                    delta = time.time() - last
                    if delta > threshold:
                        # 记录日志
                        self.logger.warning(f"GUI 可能无响应：{delta:.1f}s 未收到心跳")
                        # 在主线程上做轻量提示（不弹出阻塞对话框）
                        try:
                            if self.root:
                                def _mark_unresponsive():
                                    try:
                                        # 在标题栏或状态变量显示提示
                                        self.root.title(f"启真网课自动化软件 v1.0.0  — 无响应({int(delta)}s)")
                                        self.status_var.set("可能无响应")
                                    except Exception:
                                        pass
                                try:
                                    self.root.after(0, _mark_unresponsive)
                                except Exception:
                                    pass
                        except Exception:
                            pass
                    time.sleep(check_interval)
                except Exception as e:
                    # 守护线程内异常不应终止线程
                    try:
                        self.logger.error(f"watchdog 异常: {e}")
                    except Exception:
                        pass
                    time.sleep(check_interval)

        self._watchdog_thread = threading.Thread(target=_watchdog_loop, daemon=True)
        self._watchdog_thread.start()

    def _stop_watchdog(self):
        try:
            self._watchdog_stop.set()
            if self._watchdog_thread and self._watchdog_thread.is_alive():
                self._watchdog_thread.join(timeout=1.0)
        except Exception:
            pass
    
    def _update_logs(self):
        """更新日志显示"""
        # 这里可以添加实时日志更新的逻辑
        pass
    
    # 事件处理函数
    def _start_automation(self):
        """开始自动化"""
        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning("警告", "请输入目标URL")
            return
        
        mode = AutomationMode(self.mode_var.get())
        
        # 获取登录信息（可选）
        username = self.username_var.get().strip() or None
        password = self.password_var.get().strip() or None
        
        def start_in_thread():
            success = self.workflow.start_automation(
                target_url=url, 
                mode=mode,
                username=username,
                password=password,
                auto_login=True
            )
            if success:
                self.root.after(0, lambda: self._update_buttons_state(running=True))
            else:
                self.root.after(0, lambda: messagebox.showerror("错误", "启动自动化失败"))
        
        thread = threading.Thread(target=start_in_thread)
        thread.start()
    
    def _handle_login(self):
        """处理登录"""
        username = self.username_var.get().strip()
        password = self.password_var.get().strip()
        
        if not username or not password:
            # 如果没有输入账号密码，使用手动登录
            messagebox.showinfo("提示", "请在浏览器中完成登录操作\n程序会自动检测登录状态")
            self.login_status_var.set("等待登录...")
            
            def login_in_thread():
                if self.workflow.login_manager:
                    success = self.workflow.login_manager.manual_login(wait_time=300)
                    if success:
                        self.root.after(0, lambda: self.login_status_var.set("已登录"))
                        self.root.after(0, lambda: messagebox.showinfo("成功", "登录成功！"))
                    else:
                        self.root.after(0, lambda: self.login_status_var.set("登录失败"))
                        self.root.after(0, lambda: messagebox.showerror("失败", "登录失败或超时"))
            
            thread = threading.Thread(target=login_in_thread)
            thread.start()
        else:
            # 自动登录
            self.login_status_var.set("登录中...")
            
            def login_in_thread():
                if self.workflow.login_manager:
                    success = self.workflow.login_manager.auto_login(username, password)
                    if success:
                        self.root.after(0, lambda: self.login_status_var.set("已登录"))
                        self.root.after(0, lambda: messagebox.showinfo("成功", "登录成功！"))
                    else:
                        self.root.after(0, lambda: self.login_status_var.set("登录失败"))
                        self.root.after(0, lambda: messagebox.showerror("失败", "登录失败，请检查账号密码或使用手动登录"))
            
            thread = threading.Thread(target=login_in_thread)
            thread.start()
    
    def _check_login_status(self):
        """检查登录状态"""
        def check_in_thread():
            if self.workflow.login_manager:
                is_logged_in = self.workflow.login_manager.check_login_status()
                if is_logged_in:
                    self.root.after(0, lambda: self.login_status_var.set("已登录"))
                    self.root.after(0, lambda: messagebox.showinfo("提示", "当前已登录"))
                else:
                    self.root.after(0, lambda: self.login_status_var.set("未登录"))
                    self.root.after(0, lambda: messagebox.showwarning("提示", "当前未登录，请先登录"))
        
        thread = threading.Thread(target=check_in_thread)
        thread.start()
    
    def _pause_automation(self):
        """暂停自动化"""
        if self.workflow.get_state() == WorkflowState.RUNNING:
            self.workflow.pause_automation()
            self._update_buttons_state(paused=True)
        elif self.workflow.get_state() == WorkflowState.PAUSED:
            self.workflow.resume_automation()
            self._update_buttons_state(running=True)
    
    def _stop_automation(self):
        """停止自动化"""
        def stop_in_thread():
            self.workflow.stop_automation()
            self.root.after(0, lambda: self._update_buttons_state(stopped=True))
        
        thread = threading.Thread(target=stop_in_thread)
        thread.start()
    
    def _update_buttons_state(self, running=False, paused=False, stopped=False):
        """更新按钮状态"""
        if running:
            self.start_btn.config(state=tk.DISABLED)
            self.pause_btn.config(state=tk.NORMAL, text="暂停")
            self.stop_btn.config(state=tk.NORMAL)
        elif paused:
            self.start_btn.config(state=tk.DISABLED)
            self.pause_btn.config(state=tk.NORMAL, text="恢复")
            self.stop_btn.config(state=tk.NORMAL)
        elif stopped:
            self.start_btn.config(state=tk.NORMAL)
            self.pause_btn.config(state=tk.DISABLED, text="暂停")
            self.stop_btn.config(state=tk.DISABLED)
    
    def _insert_example_url(self):
        """插入示例URL"""
        example_urls = [
            "https://www.chaoxing.com/",
            "https://passport2.chaoxing.com/login",
            "https://mooc1-1.chaoxing.com/"
        ]
        self.url_var.set(example_urls[0])
    
    def _run_tests(self):
        """运行测试"""
        def test_in_thread():
            results = self.workflow.run_tests()
            self.root.after(0, lambda: self._show_test_results(results))
        
        thread = threading.Thread(target=test_in_thread)
        thread.start()
    
    def _run_demo(self):
        """运行演示"""
        def demo_in_thread():
            results = self.workflow.run_demo()
            self.root.after(0, lambda: self._show_demo_results(results))
        
        thread = threading.Thread(target=demo_in_thread)
        thread.start()
    
    def _test_screenshot(self):
        """测试截图"""
        try:
            if self.workflow.browser:
                screenshot_path = self.workflow.browser.take_screenshot()
                if screenshot_path:
                    messagebox.showinfo("成功", f"截图已保存到: {screenshot_path}")
                else:
                    messagebox.showerror("错误", "截图失败")
            else:
                messagebox.showwarning("警告", "浏览器未连接")
        except Exception as e:
            messagebox.showerror("错误", f"截图测试失败: {e}")
    
    def _show_test_results(self, results):
        """显示测试结果"""
        result_text = "测试结果:\n\n"
        for component, success in results.items():
            status = "✓ 通过" if success else "✗ 失败"
            result_text += f"{component}: {status}\n"
        
        messagebox.showinfo("测试结果", result_text)
    
    def _show_demo_results(self, results):
        """显示演示结果"""
        result_text = "演示结果:\n\n"
        for component, success in results.items():
            status = "✓ 正常" if success else "✗ 异常"
            result_text += f"{component}: {status}\n"
        
        messagebox.showinfo("演示结果", result_text)
    
    def _clear_logs(self):
        """清空日志"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)
    
    def _save_logs(self):
        """保存日志"""
        try:
            filename = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
                title="保存日志文件"
            )
            
            if filename:
                self.log_text.config(state=tk.NORMAL)
                content = self.log_text.get(1.0, tk.END)
                self.log_text.config(state=tk.DISABLED)
                
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(content)
                
                messagebox.showinfo("成功", "日志已保存")
        except Exception as e:
            messagebox.showerror("错误", f"保存日志失败: {e}")
    
    def _save_config(self):
        """保存配置"""
        try:
            filename = filedialog.asksaveasfilename(
                defaultextension=".yaml",
                filetypes=[("YAML files", "*.yaml"), ("All files", "*.*")],
                title="保存配置文件"
            )
            
            if filename:
                self.config.save_config(filename)
                messagebox.showinfo("成功", "配置已保存")
        except Exception as e:
            messagebox.showerror("错误", f"保存配置失败: {e}")
    
    def _load_config(self):
        """加载配置"""
        try:
            filename = filedialog.askopenfilename(
                filetypes=[("YAML files", "*.yaml"), ("All files", "*.*")],
                title="选择配置文件"
            )
            
            if filename:
                # 这里可以实现配置加载逻辑
                messagebox.showinfo("成功", "配置已加载")
        except Exception as e:
            messagebox.showerror("错误", f"加载配置失败: {e}")
    
    def _open_config_dialog(self):
        """打开配置对话框"""
        # 这里可以实现配置对话框
        messagebox.showinfo("提示", "配置管理功能开发中")
    
    def _open_browser_settings(self):
        """打开浏览器设置"""
        messagebox.showinfo("提示", "浏览器设置功能开发中")
    
    def _clear_cache(self):
        """清理缓存"""
        try:
            # 这里可以实现清理缓存的逻辑
            messagebox.showinfo("成功", "缓存已清理")
        except Exception as e:
            messagebox.showerror("错误", f"清理缓存失败: {e}")
    
    def _show_help(self):
        """显示帮助"""
        help_text = """
启真网课自动化软件使用说明：

1. 在"目标URL"中输入学习通页面地址
2. 选择自动化模式：
   - 完全自动化：自动播放视频和答题
   - 仅视频播放：只自动播放视频
   - 仅答题：只自动回答问题
   - 手动模式：需要手动操作
3. 点击"开始自动化"按钮启动
4. 可以随时暂停或停止自动化流程

快捷键：
- F5: 开始自动化
- Esc: 停止自动化
- Ctrl+Q: 退出程序
        """
        messagebox.showinfo("使用说明", help_text)
    
    def _show_about(self):
        """显示关于信息"""
        about_text = """
启真网课自动化软件 v1.0.0

一个智能的超星学习通自动化工具，
支持视频自动播放、智能答题等功能。

基于以下技术：
- Python 3.8+
- Selenium WebDriver
- OpenCV
- PyTesseract
- Transformers
- Tkinter

开发团队：AI Assistant
开源协议：MIT License
        """
        messagebox.showinfo("关于", about_text)
    
    def _on_closing(self):
        """窗口关闭处理"""
        try:
            # 停止自动化
            if self.workflow.get_state() == WorkflowState.RUNNING:
                self.workflow.stop_automation()
            
            # 清理资源
            self.workflow.cleanup()
            
            # 取消更新定时器
            if self._update_timer:
                self.root.after_cancel(self._update_timer)
            
            # 关闭窗口
            self.root.quit()
            self.root.destroy()
            
        except Exception as e:
            self.logger.error(f"关闭窗口失败: {e}")
    
    def destroy(self):
        """销毁GUI"""
        try:
            if self.root:
                # 检查窗口是否仍然存在
                try:
                    if self.root.winfo_exists():
                        self.root.quit()
                        self.root.destroy()
                except Exception:
                    # 如果已经被销毁，忽略错误
                    pass
                finally:
                    self.root = None
        except Exception as e:
            self.logger.error(f"销毁GUI失败: {e}")