@echo off
title font-Mimic Launcher
echo Starting font-Mimic...
cd /d "%~dp0"
python run_offline.py
if %ERRORLEVEL% neq 0 (
    echo.
    echo An error occurred while starting the application.
    pause
)
