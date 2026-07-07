@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist .venv\Scripts\python.exe (
    echo まず scripts\setup.bat を実行してセットアップしてください。
    pause
    exit /b 1
)

echo arange を起動しています... (ブラウザが自動で開きます)
.venv\Scripts\python app.py
pause
