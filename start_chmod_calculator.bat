@echo off
setlocal

cd /d "%~dp0"

where py >nul 2>nul
if %errorlevel%==0 (
    py -3 chmod_calculator.py
) else (
    python chmod_calculator.py
)

if errorlevel 1 (
    echo.
    echo 启动失败，请确认已经安装 Python，并且可以在命令行运行 py 或 python。
    pause
)

endlocal
