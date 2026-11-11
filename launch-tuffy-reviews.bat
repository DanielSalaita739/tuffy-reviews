
@echo off
setlocal
title Tuffy Reviews Launcher
cd /d "%~dp0"

echo ========================================
echo       TUFFY REVIEWS LAUNCHER
echo ========================================
echo.

REM Verify backend startup script exists
if not exist "start-backend.bat" (
    echo ERROR: start-backend.bat not found.
    pause
    exit /b 1
)

REM Start backend in a separate terminal
echo Starting Tuffy Reviews backend...
start "Tuffy Reviews Backend" "%~dp0start-backend.bat"

echo.
echo Select your browser:
echo.
echo [1] Google Chrome
echo [2] Microsoft Edge
echo [3] Brave
echo [4] Opera
echo.
set /p browser="Enter a number (1-4): "

if "%browser%"=="1" (
    set "BROWSER_URL=chrome://extensions/"
    set "BROWSER_EXE=chrome.exe"
) else if "%browser%"=="2" (
    set "BROWSER_URL=edge://extensions/"
    set "BROWSER_EXE=msedge.exe"
) else if "%browser%"=="3" (
    set "BROWSER_URL=brave://extensions/"
    set "BROWSER_EXE=brave.exe"
) else if "%browser%"=="4" (
    set "BROWSER_URL=opera://extensions/"
    set "BROWSER_EXE=opera.exe"
) else (
    echo Invalid selection.
    pause
    exit /b 1
)

REM Locate browser executable
where "%BROWSER_EXE%" >nul 2>&1

if %errorlevel%==0 (
    start "" "%BROWSER_EXE%" "%BROWSER_URL%"
) else (
    echo.
    echo Browser executable not found in PATH.
    echo Open your browser manually and navigate to:
    echo %BROWSER_URL%
)

echo.
echo ========================================
echo BACKEND STARTUP REQUESTED
echo ========================================
echo.
echo Check the backend window for startup success or errors.
echo Backend: http://127.0.0.1:8000
echo The saved Walmart product is prepared automatically on startup.
echo.
echo If this is your first time:
echo 1. Enable Developer mode.
echo 2. Click Load unpacked.
echo 3. Select the project's extension folder.
echo.
echo If already installed, open Tuffy Reviews.
echo.
pause
