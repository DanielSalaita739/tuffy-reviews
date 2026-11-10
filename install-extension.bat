
@echo off
setlocal
title Tuffy Reviews Extension Setup
cd /d "%~dp0"

echo ========================================
echo      TUFFY REVIEWS EXTENSION SETUP
echo ========================================
echo.

if not exist "extension\manifest.json" (
    echo ERROR: Extension manifest.json not found.
    pause
    exit /b 1
)

echo Select your browser:
echo.
echo [1] Google Chrome
echo [2] Microsoft Edge
echo [3] Brave
echo [4] Opera
echo.
set /p browser="Enter a number (1-4): "

if "%browser%"=="1" (
    set "BROWSER_NAME=Google Chrome"
    set "BROWSER_URL=chrome://extensions/"
    set "BROWSER_EXE=chrome.exe"
) else if "%browser%"=="2" (
    set "BROWSER_NAME=Microsoft Edge"
    set "BROWSER_URL=edge://extensions/"
    set "BROWSER_EXE=msedge.exe"
) else if "%browser%"=="3" (
    set "BROWSER_NAME=Brave"
    set "BROWSER_URL=brave://extensions/"
    set "BROWSER_EXE=brave.exe"
) else if "%browser%"=="4" (
    set "BROWSER_NAME=Opera"
    set "BROWSER_URL=opera://extensions/"
    set "BROWSER_EXE=opera.exe"
) else (
    echo Invalid selection.
    pause
    exit /b 1
)

echo.
echo Opening extension folder...
start "" explorer.exe "%CD%\extension"

echo Opening %BROWSER_NAME% extension settings...

REM Find browser executable through Windows PATH
where "%BROWSER_EXE%" >nul 2>&1

if %errorlevel%==0 (
    start "" "%BROWSER_EXE%" "%BROWSER_URL%"
) else (
    echo Could not locate the browser executable.
    echo.
    echo Open %BROWSER_NAME% manually and visit:
    echo %BROWSER_URL%
)

echo.
echo ========================================
echo INSTALLATION INSTRUCTIONS
echo ========================================
echo.
echo 1. Enable Developer mode if available.
echo 2. Click Load unpacked.
echo 3. Select the extension folder.
echo 4. Pin Tuffy Reviews to the toolbar.
echo.
pause
