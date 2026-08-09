@echo off
title Handwritten Notes Generator Launcher
echo Starting Handwritten Notes Generator...
cd /d "e:\Handwritten Notes Generator"
python run_offline.py
if %ERRORLEVEL% neq 0 (
    echo.
    echo An error occurred while starting the application.
    pause
)
