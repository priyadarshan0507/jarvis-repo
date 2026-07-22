@echo off
color 0A
cls

echo Running MARK XXXIX from the local virtual environment...

pushd "%~dp0"
if not exist "venv\Scripts\python.exe" (
    echo ❌ Virtual environment not found.
    echo Please run setup_windows.bat first.
    pause
    popd
    exit /b 1
)

"%~dp0venv\Scripts\python.exe" "%~dp0main.py"
set exitCode=%ERRORLEVEL%

popd
exit /b %exitCode%
