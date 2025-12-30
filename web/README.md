# Qizhen Web Frontend (计划)

前端将使用 Vite + React + TypeScript + Tailwind 搭建，二次元风格主题，调用本地 FastAPI 接口：

- API 基础地址：`http://127.0.0.1:8000`
- 关键接口：
  - `POST /api/login/manual-start`（扫码/手动登录）
  - `POST /api/login/ensure`（Cookie/自动登录）
  - `GET /api/login/status`（登录状态）
  - `GET /api/courses`（课程/章节/任务点，待实现）
  - `POST /api/automation/start`（启动自动化，当前使用 URL 兜底）
  - `GET /api/automation/status`（进度/状态）

待办：
- 初始化 Vite + React + TS + Tailwind 项目结构
- 设计二次元主题：霓虹渐变背景、玻璃拟态卡片、插画位
- 组件：登录卡、课程列表、多选、进度面板、日志面板

