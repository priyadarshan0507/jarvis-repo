@echo off
REM JARVIS Launcher Batch File
REM This file launches JARVIS with proper environment setup

echo ========================================
echo         JARVIS AI Assistant
echo ========================================
echo.

cd /d "%~dp0"

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python and add it to your PATH
    pause
    exit /b 1
)

REM Check if virtual environment exists and activate it
if exist "venv\Scripts\activate.bat" (
    echo Activating virtual environment...
    call venv\Scripts\activate.bat
) else if exist "env\Scripts\activate.bat" (
    echo Activating virtual environment...
    call env\Scripts\activate.bat
) else (
    echo No virtual environment found, using system Python...
)

REM Launch JARVIS
echo Starting JARVIS...
python main.py

REM Keep window open if there's an error
if errorlevel 1 (
    echo.
    echo JARVIS exited with error code %errorlevel%
    echo Press any key to close...
    pause >nul
)

exit /b %errorlevel%