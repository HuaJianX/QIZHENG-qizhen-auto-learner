# -*- coding: utf-8 -*-
"""
视频状态监控器
实时监控视频播放状态，包括播放、暂停、结束、进度等
"""

import time
import threading
import logging
from typing import Optional, Callable, Dict, Any, Union
from dataclasses import dataclass, field
from enum import Enum

from ..core.exceptions import BrowserException
from ..core.config_manager import MonitoringConfig
from ..core.logger_setup import log_performance


class VideoState(Enum):
    """视频状态枚举"""
    STOPPED = "stopped"      # 停止
    PLAYING = "playing"      # 播放中
    PAUSED = "paused"        # 暂停
    ENDED = "ended"          # 播放结束
    BUFFERING = "buffering"  # 缓冲中
    ERROR = "error"          # 错误状态


@dataclass
class VideoStatus:
    """视频状态信息"""
    state: VideoState = VideoState.STOPPED
    current_time: float = 0.0      # 当前播放时间(秒)
    duration: float = 0.0          # 视频总时长(秒)
    progress: float = 0.0          # 播放进度(0-1)
    volume: float = 0.0            # 音量(0-1)
    playback_rate: float = 1.0     # 播放速率
    is_muted: bool = False         # 是否静音
    buffered: float = 0.0          # 已缓冲时长(秒)
    quality: Optional[str] = None  # 视频质量
    timestamp: float = field(default_factory=time.time)  # 状态更新时间


class VideoMonitor:
    """视频状态监控器"""
    
    def __init__(self, browser_connector, config: MonitoringConfig):
        self.browser = browser_connector
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # 监控状态
        self._monitoring = False
        self._monitor_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        
        # 当前视频状态
        self._current_status = VideoStatus()
        self._previous_status = VideoStatus()
        
        # 回调函数
        self._callbacks: Dict[str, List[Callable]] = {
            "state_change": [],
            "play_start": [],
            "play_end": [],
            "pause": [],
            "progress_update": [],
            "error": []
        }
        
        # JavaScript脚本
        self._js_scripts = {
            "get_video_element": """
                function getVideoElement() {
                    var videos = document.getElementsByTagName('video');
                    if (videos.length > 0) {
                        return videos[0];
                    }
                    
                    // 尝试查找其他可能的视频容器
                    var possibleSelectors = [
                        'video',
                        '.video-js',
                        '.html5-video-player',
                        '[id*="video"]',
                        '[class*="video"]'
                    ];
                    
                    for (var selector of possibleSelectors) {
                        var element = document.querySelector(selector);
                        if (element && element.tagName === 'VIDEO') {
                            return element;
                        }
                    }
                    
                    return null;
                }
                return getVideoElement();
            """,
            
            "get_video_status": """
                function getVideoStatus(video) {
                    if (!video) return null;
                    
                    return {
                        currentTime: video.currentTime || 0,
                        duration: video.duration || 0,
                        paused: video.paused || true,
                        ended: video.ended || false,
                        volume: video.volume || 0,
                        muted: video.muted || false,
                        playbackRate: video.playbackRate || 1,
                        buffered: video.buffered.length > 0 ? 
                            video.buffered.end(video.buffered.length - 1) : 0,
                        readyState: video.readyState || 0,
                        networkState: video.networkState || 0,
                        error: video.error ? video.error.code : null
                    };
                }
                
                var video = arguments[0];
                return getVideoStatus(video);
            """,
            
            "play_video": """
                function playVideo(video) {
                    if (video && video.paused) {
                        return video.play();
                    }
                    return Promise.resolve();
                }
                
                var video = arguments[0];
                return playVideo(video);
            """,
            
            "pause_video": """
                function pauseVideo(video) {
                    if (video && !video.paused) {
                        video.pause();
                    }
                }
                
                var video = arguments[0];
                pauseVideo(video);
            """,
            
            "set_playback_rate": """
                function setPlaybackRate(video, rate) {
                    if (video) {
                        video.playbackRate = rate;
                    }
                }
                
                var video = arguments[0];
                var rate = arguments[1];
                setPlaybackRate(video, rate);
            """,
            
            "seek_to": """
                function seekTo(video, time) {
                    if (video && video.duration > 0) {
                        video.currentTime = Math.min(Math.max(0, time), video.duration);
                    }
                }
                
                var video = arguments[0];
                var time = arguments[1];
                seekTo(video, time);
            """,
            
            "is_video_player_ready": """
                function isVideoPlayerReady() {
                    var video = arguments[0];
                    return video && video.readyState >= 2; // HAVE_METADATA
                }
                
                var video = arguments[0];
                return isVideoPlayerReady(video);
            """
        }
    
    def start_monitoring(self) -> bool:
        """
        开始视频监控
        
        Returns:
            bool: 是否成功启动
        """
        try:
            if self._monitoring:
                self.logger.warning("监控已在运行中")
                return True
            
            if not self.browser.is_connected():
                raise BrowserException("浏览器未连接")
            
            self.logger.info("开始视频状态监控...")
            self._monitoring = True
            self._stop_event.clear()
            
            # 启动监控线程
            self._monitor_thread = threading.Thread(
                target=self._monitoring_loop,
                name="VideoMonitor",
                daemon=True
            )
            self._monitor_thread.start()
            
            return True
            
        except Exception as e:
            self.logger.error(f"启动监控失败: {e}")
            self._monitoring = False
            return False
    
    def stop_monitoring(self) -> bool:
        """
        停止视频监控
        
        Returns:
            bool: 是否成功停止
        """
        try:
            if not self._monitoring:
                return True
            
            self.logger.info("停止视频状态监控...")
            self._monitoring = False
            self._stop_event.set()
            
            # 等待监控线程结束
            if self._monitor_thread and self._monitor_thread.is_alive():
                self._monitor_thread.join(timeout=5.0)
            
            self._monitor_thread = None
            return True
            
        except Exception as e:
            self.logger.error(f"停止监控失败: {e}")
            return False
    
    def _monitoring_loop(self):
        """监控循环"""
        self.logger.debug("视频监控循环已启动")
        
        while self._monitoring and not self._stop_event.is_set():
            try:
                # 获取视频状态
                status = self.get_video_status()
                
                if status:
                    # 更新状态
                    self._update_status(status)
                    
                    # 检查状态变化并触发回调
                    self._check_state_changes()
                
                # 等待下一次检查
                self._stop_event.wait(self.config.video_poll_interval)
                
            except Exception as e:
                self.logger.error(f"监控循环错误: {e}")
                self._trigger_callback("error", e)
                self._stop_event.wait(self.config.video_poll_interval)
        
        self.logger.debug("视频监控循环已结束")
    
    def get_video_status(self) -> Optional[VideoStatus]:
        """
        获取当前视频状态
        
        Returns:
            VideoStatus对象或None
        """
        try:
            # 查找视频元素
            video_element = self.browser.execute_script(self._js_scripts["get_video_element"])
            
            if not video_element:
                return None
            
            # 获取视频状态
            status_data = self.browser.execute_script(
                self._js_scripts["get_video_status"], 
                video_element
            )
            
            if not status_data:
                return None
            
            # 确定视频状态
            state = self._determine_video_state(status_data)
            
            # 计算进度
            progress = 0.0
            if status_data.get('duration', 0) > 0:
                progress = status_data.get('currentTime', 0) / status_data.get('duration', 1)
            
            # 创建状态对象
            status = VideoStatus(
                state=state,
                current_time=status_data.get('currentTime', 0.0),
                duration=status_data.get('duration', 0.0),
                progress=progress,
                volume=status_data.get('volume', 0.0),
                playback_rate=status_data.get('playbackRate', 1.0),
                is_muted=status_data.get('muted', False),
                buffered=status_data.get('buffered', 0.0),
                timestamp=time.time()
            )
            
            return status
            
        except Exception as e:
            self.logger.error(f"获取视频状态失败: {e}")
            return None
    
    def _determine_video_state(self, status_data: Dict[str, Any]) -> VideoState:
        """确定视频状态"""
        try:
            # 检查错误状态
            if status_data.get('error') is not None:
                return VideoState.ERROR
            
            # 检查网络状态
            network_state = status_data.get('networkState', 0)
            if network_state == 3:  # NETWORK_NO_SOURCE
                return VideoState.ERROR
            
            # 检查就绪状态
            ready_state = status_data.get('readyState', 0)
            if ready_state < 2:  # 小于HAVE_METADATA
                return VideoState.STOPPED
            
            # 检查播放状态
            if status_data.get('ended', False):
                return VideoState.ENDED
            elif status_data.get('paused', True):
                return VideoState.PAUSED
            else:
                # 检查是否正在缓冲
                if self._is_buffering(status_data):
                    return VideoState.BUFFERING
                else:
                    return VideoState.PLAYING
        
        except Exception as e:
            self.logger.error(f"确定视频状态失败: {e}")
            return VideoState.ERROR
    
    def _is_buffering(self, status_data: Dict[str, Any]) -> bool:
        """检查是否正在缓冲"""
        try:
            current_time = status_data.get('currentTime', 0)
            buffered = status_data.get('buffered', 0)
            
            # 如果当前时间接近缓冲结束，可能正在缓冲
            if buffered > 0 and abs(current_time - buffered) < 1.0:
                return True
            
            return False
            
        except Exception:
            return False
    
    def _update_status(self, new_status: VideoStatus):
        """更新视频状态"""
        self._previous_status = self._current_status
        self._current_status = new_status
    
    def _check_state_changes(self):
        """检查状态变化并触发回调"""
        try:
            current = self._current_status
            previous = self._previous_status
            
            # 状态变化
            if current.state != previous.state:
                self._trigger_callback("state_change", current, previous)
                
                # 特定状态变化的回调
                if current.state == VideoState.PLAYING and previous.state != VideoState.PLAYING:
                    self._trigger_callback("play_start", current)
                elif current.state == VideoState.ENDED and previous.state != VideoState.ENDED:
                    self._trigger_callback("play_end", current)
                elif current.state == VideoState.PAUSED and previous.state != VideoState.PAUSED:
                    self._trigger_callback("pause", current)
            
            # 进度更新
            if abs(current.progress - previous.progress) > 0.01:  # 1%的变化
                self._trigger_callback("progress_update", current)
        
        except Exception as e:
            self.logger.error(f"检查状态变化失败: {e}")
    
    def _trigger_callback(self, event_type: str, *args):
        """触发回调函数"""
        callbacks = self._callbacks.get(event_type, [])
        for callback in callbacks:
            try:
                callback(*args)
            except Exception as e:
                self.logger.error(f"回调函数执行失败: {e}")
    
    def add_callback(self, event_type: str, callback: Callable):
        """
        添加回调函数
        
        Args:
            event_type: 事件类型
            callback: 回调函数
        """
        if event_type in self._callbacks:
            self._callbacks[event_type].append(callback)
        else:
            self.logger.warning(f"未知的事件类型: {event_type}")
    
    def remove_callback(self, event_type: str, callback: Callable):
        """
        移除回调函数
        
        Args:
            event_type: 事件类型
            callback: 回调函数
        """
        if event_type in self._callbacks and callback in self._callbacks[event_type]:
            self._callbacks[event_type].remove(callback)
    
    def play_video(self) -> bool:
        """
        播放视频
        
        Returns:
            bool: 是否成功
        """
        try:
            video_element = self.browser.execute_script(self._js_scripts["get_video_element"])
            if not video_element:
                return False
            
            self.browser.execute_script(self._js_scripts["play_video"], video_element)
            self.logger.info("已开始播放视频")
            return True
            
        except Exception as e:
            self.logger.error(f"播放视频失败: {e}")
            return False
    
    def pause_video(self) -> bool:
        """
        暂停视频
        
        Returns:
            bool: 是否成功
        """
        try:
            video_element = self.browser.execute_script(self._js_scripts["get_video_element"])
            if not video_element:
                return False
            
            self.browser.execute_script(self._js_scripts["pause_video"], video_element)
            self.logger.info("已暂停视频")
            return True
            
        except Exception as e:
            self.logger.error(f"暂停视频失败: {e}")
            return False
    
    def set_playback_rate(self, rate: float) -> bool:
        """
        设置播放速率
        
        Args:
            rate: 播放速率 (如 1.0, 1.25, 1.5, 2.0)
            
        Returns:
            bool: 是否成功
        """
        try:
            if not 0.25 <= rate <= 16.0:
                self.logger.warning(f"播放速率超出合理范围: {rate}")
                return False
            
            video_element = self.browser.execute_script(self._js_scripts["get_video_element"])
            if not video_element:
                return False
            
            self.browser.execute_script(self._js_scripts["set_playback_rate"], video_element, rate)
            self.logger.info(f"已将播放速率设置为: {rate}x")
            return True
            
        except Exception as e:
            self.logger.error(f"设置播放速率失败: {e}")
            return False
    
    def seek_to(self, time_seconds: float) -> bool:
        """
        跳转到指定时间
        
        Args:
            time_seconds: 目标时间(秒)
            
        Returns:
            bool: 是否成功
        """
        try:
            video_element = self.browser.execute_script(self._js_scripts["get_video_element"])
            if not video_element:
                return False
            
            self.browser.execute_script(self._js_scripts["seek_to"], video_element, time_seconds)
            self.logger.info(f"已跳转到: {time_seconds}秒")
            return True
            
        except Exception as e:
            self.logger.error(f"跳转失败: {e}")
            return False
    
    def wait_for_video_ready(self, timeout: int = 10) -> bool:
        """
        等待视频播放器就绪
        
        Args:
            timeout: 超时时间
            
        Returns:
            bool: 是否就绪
        """
        try:
            start_time = time.time()
            while time.time() - start_time < timeout:
                video_element = self.browser.execute_script(self._js_scripts["get_video_element"])
                if video_element:
                    is_ready = self.browser.execute_script(
                        self._js_scripts["is_video_player_ready"], 
                        video_element
                    )
                    if is_ready:
                        return True
                
                time.sleep(0.5)
            
            return False
            
        except Exception as e:
            self.logger.error(f"等待视频就绪失败: {e}")
            return False
    
    def get_current_status(self) -> Optional[VideoStatus]:
        """
        获取当前视频状态
        
        Returns:
            当前视频状态
        """
        return self._current_status
    
    def is_monitoring(self) -> bool:
        """检查是否正在监控"""
        return self._monitoring
    
    def get_video_duration(self) -> Optional[float]:
        """获取视频总时长"""
        status = self.get_current_status()
        return status.duration if status else None
    
    def get_video_progress(self) -> Optional[float]:
        """获取视频播放进度"""
        status = self.get_current_status()
        return status.progress if status else None
    
    def is_video_playing(self) -> bool:
        """检查视频是否正在播放"""
        status = self.get_current_status()
        return status.state == VideoState.PLAYING if status else False
    
    def is_video_paused(self) -> bool:
        """检查视频是否暂停"""
        status = self.get_current_status()
        return status.state == VideoState.PAUSED if status else False
    
    def is_video_ended(self) -> bool:
        """检查视频是否播放结束"""
        status = self.get_current_status()
        return status.state == VideoState.ENDED if status else False