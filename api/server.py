#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
本地接口服务（FastAPI）
提供登录、课程、自动化控制接口，供前端调用。
当前版本为最小可用骨架，部分功能为 TODO。
"""

import asyncio
import logging
import threading
import time
from pathlib import Path
from typing import List, Optional, Dict, Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pathlib import Path

from src.core.config_manager import ConfigManager
from src.automation.workflow_controller import WorkflowController, AutomationMode


logger = logging.getLogger(__name__)

# 全局实例（简化处理）
config_manager = ConfigManager()
workflow = WorkflowController(config_manager)
workflow.initialize_components()

# 队列状态（内存）
QUEUE_STATE = {
    "queue": [],
    "current": None
}

# 持久化队列文件
QUEUE_FILE = Path('cache') / 'queue.json'
QUEUE_FILE.parent.mkdir(parents=True, exist_ok=True)

# 加载持久化队列（如果存在）
try:
    if QUEUE_FILE.exists():
        import json as _json
        data = _json.loads(QUEUE_FILE.read_text(encoding='utf-8'))
        QUEUE_STATE['queue'] = data.get('queue', [])
        QUEUE_STATE['current'] = data.get('current')
except Exception:
    pass

app = FastAPI(title="Qizhen Auto-Learner API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class LoginRequest(BaseModel):
    username: Optional[str] = None
    password: Optional[str] = None
    manual: bool = True  # 是否允许手动登录（扫码）


class StartRequest(BaseModel):
    courses: Optional[List[str]] = None  # 课程ID列表（TODO：待实现课程扫描）
    urls: Optional[List[str]] = None     # 直接提供的课程/任务URL列表
    mode: Optional[str] = "full_auto"
    url: Optional[str] = None  # 兜底 URL（单个）
    username: Optional[str] = None
    password: Optional[str] = None
    duration_per_url: Optional[int] = 3600  # 每个 URL 的最大运行时长（秒），默认3600

# ====== 临时示例课程数据（后续替换为真实解析） ======
SAMPLE_COURSES: List[Dict[str, Any]] = [
    {
        "id": "demo-1",
        "name": "示例课程：Python 入门",
        "tasks": [
            {
                "id": "demo-1-video-1",
                "type": "video",
                "title": "第1章 示例视频",
                "url": "https://mooc1-1.chaoxing.com/mycourse/studentstudy?chapterId=demo1",
            },
            {
                "id": "demo-1-quiz-1",
                "type": "quiz",
                "title": "第1章 示例测验",
                "url": "https://mooc1-1.chaoxing.com/work/doHomeWorkNew?quizId=demo1",
            },
        ],
    },
    {
        "id": "demo-2",
        "name": "示例课程：数据结构",
        "tasks": [
            {
                "id": "demo-2-video-1",
                "type": "video",
                "title": "第1章 示例视频",
                "url": "https://mooc1-1.chaoxing.com/mycourse/studentstudy?chapterId=demo2",
            }
        ],
    },
]


@app.get("/api/login/status")
def login_status():
    if not workflow.login_manager:
        raise HTTPException(status_code=500, detail="Login manager not initialized")
    status = workflow.login_manager.check_login_status()
    return {"logged_in": status}


@app.post("/api/login/manual-start")
def login_manual_start():
    """
    进入登录页以扫码/手动登录。
    """
    if not workflow.login_manager:
        raise HTTPException(status_code=500, detail="Login manager not initialized")
    ok = workflow.login_manager.manual_login(wait_time=300)
    return {"logged_in": ok}


@app.post("/api/login/ensure")
def login_ensure(req: LoginRequest):
    if not workflow.login_manager:
        raise HTTPException(status_code=500, detail="Login manager not initialized")
    ok = workflow.login_manager.ensure_logged_in(
        username=req.username,
        password=req.password,
        use_cookie=True,
        manual_fallback=req.manual,
    )
    if not ok:
        raise HTTPException(status_code=401, detail="Login failed")
    return {"logged_in": True}


@app.get("/api/courses")
def list_courses():
    """
    TODO: 解析学习通课程列表并返回结构化数据。
    优先尝试使用 ChaoxingAdapter 扫描当前页面任务。
    """
    # 优先使用真实扫描结果
    try:
        if getattr(workflow, "chaoxing_adapter", None):
            tasks = workflow.chaoxing_adapter.scan_tasks_on_current_page()
            if tasks:
                return {
                    "courses": [
                        {
                            "id": "current-page",
                            "name": "当前页面扫描",
                            "tasks": tasks,
                        }
                    ],
                    "todo": False,
                }
    except Exception as e:
        logger.error(f"list_courses 扫描任务失败: {e}")

    # 回退到示例课程
    return {"courses": SAMPLE_COURSES, "todo": True}


@app.post("/api/automation/start")
def automation_start(req: StartRequest):
    """
    支持传入 urls 列表；暂时取第一个 URL 作为入口。
    """
    target_url = None
    urls: List[str] = []

    # 优先使用显式 urls
    if req.urls:
        target_urls = [u for u in req.urls if u]
    else:
        target_urls = []

    # 兼容单 url
    if req.url:
        target_urls.append(req.url)

    # 如果提供了 course ids，则取对应课程的 task url 列表
    if req.courses:
        for cid in req.courses:
            for c in SAMPLE_COURSES:
                if c["id"] == cid:
                    target_urls.extend([t["url"] for t in c.get("tasks", []) if t.get("url")])

    if not target_urls:
        raise HTTPException(status_code=400, detail="url or urls is required for now")

    mode = AutomationMode(req.mode) if req.mode else AutomationMode.FULL_AUTO

    duration_per_url = req.duration_per_url or 3600

    def queue_worker(url_list: List[str], mode: AutomationMode, username: Optional[str], password: Optional[str], duration: int):
        logger.info(f"开始处理 URL 队列，长度={len(url_list)}")
        # 设置全局队列状态
        QUEUE_STATE['queue'] = url_list.copy()
        QUEUE_STATE['current'] = None

        # 持久化队列
        try:
            import json as _json
            QUEUE_FILE.write_text(_json.dumps(QUEUE_STATE, ensure_ascii=False, indent=2), encoding='utf-8')
        except Exception:
            pass

        for u in url_list:
            try:
                QUEUE_STATE['current'] = u
                # 弹性更新队列（移除已开始项）
                try:
                    if u in QUEUE_STATE['queue']:
                        QUEUE_STATE['queue'].remove(u)
                except Exception:
                    pass

                logger.info(f"队列任务: 启动自动化 -> {u}")
                # 使用 WorkflowController 新增的同步方法确保任务按序执行并能正确检测结束
                success = workflow.run_task_and_wait(
                    target_url=u,
                    mode=mode,
                    username=username,
                    password=password,
                    auto_login=True,
                    timeout=duration,
                )

                if not success:
                    logger.warning(f"任务未成功完成或超时: {u}")

                # 小间隔后继续下一个任务
                time.sleep(1)
            except Exception as e:
                logger.error(f"处理队列 URL 出错: {e}")
                try:
                    workflow.stop_automation()
                except Exception:
                    pass

        QUEUE_STATE['current'] = None
        QUEUE_STATE['queue'] = []
        # 持久化清空
        try:
            import json as _json
            QUEUE_FILE.write_text(_json.dumps(QUEUE_STATE, ensure_ascii=False, indent=2), encoding='utf-8')
        except Exception:
            pass
        logger.info("URL 队列处理完成")

    # 后台线程处理队列，立即返回
    t = threading.Thread(target=queue_worker, args=(target_urls, mode, req.username, req.password, duration_per_url), daemon=True)
    t.start()

    return {"started": True, "queued": len(target_urls)}


@app.get("/api/queue")
def get_queue_status():
    """返回当前队列状态（内存）"""
    try:
        return QUEUE_STATE
    except Exception as e:
        logger.error(f"获取队列状态失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/logs/stream")
def stream_logs():
    """Server-Sent Events 日志流（实时推送）。"""
    async def event_generator():
        try:
            log_config = config_manager.get_logging_config()
            log_file = Path(log_config.file) if log_config and getattr(log_config, 'file', None) else Path('logs/qizhen.log')
            if not log_file.exists():
                # 等待文件被创建
                while not log_file.exists():
                    await asyncio.sleep(0.5)

            # 打开文件并移动到末尾
            with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
                f.seek(0, 2)
                while True:
                    line = f.readline()
                    if line:
                        yield f"data: {line.strip()}\n\n"
                    else:
                        await asyncio.sleep(0.5)
        except Exception as e:
            yield f"data: [STREAM ERROR] {e}\n\n"

    return StreamingResponse(event_generator(), media_type='text/event-stream')


@app.get("/api/automation/status")
def automation_status():
    state = workflow.get_state()
    stats = workflow.get_stats()
    return {
        "state": state.value,
        "stats": {
            "videos": stats.videos_watched,
            "questions": stats.questions_answered,
            "quizzes": stats.quizzes_completed,
            "errors": stats.errors_encountered,
            "runtime": stats.total_runtime,
        },
    }


@app.get("/api/logs")
def get_logs(lines: int = 200):
    """
    返回最近的日志行，默认返回最近 `lines` 行。
    """
    try:
        log_config = config_manager.get_logging_config()
        log_file = Path(log_config.file) if log_config and getattr(log_config, 'file', None) else Path('logs/qizhen.log')

        if not log_file.exists():
            return {"lines": []}

        # 读取文件尾部的若干行
        with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
            all_lines = f.read().splitlines()

        return {"lines": all_lines[-lines:]}

    except Exception as e:
        logger.error(f"获取日志失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


def run():
    import uvicorn

    uvicorn.run(
        "api.server:app",
        host="127.0.0.1",
        port=8000,
        reload=False,
        log_level="info",
    )


if __name__ == "__main__":
    run()

