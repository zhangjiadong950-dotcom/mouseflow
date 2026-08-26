@echo off
rem SmartMouseFlow 图形界面启动脚本：双击即可打开按钮式操作界面
if exist "%~dp0.venv\Scripts\pythonw.exe" (
  start "" "%~dp0.venv\Scripts\pythonw.exe" "%~dp0main.py" gui
) else (
  "%~dp0.venv\Scripts\python.exe" "%~dp0main.py" gui
)
