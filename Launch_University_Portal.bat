@echo off
title Northbridge University Management System
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment using system Python...
    python -m venv .venv
    ".venv\Scripts\python.exe" -m pip install --default-timeout=100 -r requirements.txt
)

netstat -ano | findstr ":5000 " | findstr "LISTENING" >nul
if errorlevel 1 (
    echo Starting Northbridge University Portal server...
    start "Northbridge UMS Server" /min ".venv\Scripts\python.exe" run.py
    timeout /t 3 /nobreak >nul
) else (
    echo Northbridge University Portal server is already running.
)

echo Opening http://localhost:5000 in your browser...
start "" "http://localhost:5000"
