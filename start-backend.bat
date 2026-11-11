
@echo off
title Tuffy Reviews Backend
cd /d "%~dp0"

echo ========================================
echo       TUFFY REVIEWS BACKEND
echo ========================================
echo.

REM Check for Python virtual environment
if not exist ".venv\Scripts\python.exe" (
    echo ERROR: Python virtual environment not found.
    echo Create one with: py -m venv .venv
    pause
    exit /b 1
)

REM Start the FastAPI backend
echo Starting backend server and preparing the saved Walmart product...
echo.
echo API URL: http://127.0.0.1:8000
echo API Docs: http://127.0.0.1:8000/docs
echo.
echo Press CTRL+C to stop the backend.
echo ========================================
echo.

".venv\Scripts\python.exe" -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000

echo.
echo Backend stopped.
pause
