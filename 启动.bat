@echo off
chcp 65001 >nul
cd /d "%~dp0"
python src\main.py %*
if errorlevel 1 (
    echo.
    echo 启动失败，请确保已安装Python并运行了 setup.py
    pause
)
