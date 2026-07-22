@echo off
REM JARVIS Application Setup Script
REM Creates desktop shortcuts and application launcher

echo ========================================
echo      JARVIS APPLICATION SETUP
echo ========================================
echo.

echo Creating JARVIS launcher batch file...
if exist "JARVIS_Launcher.bat" (
    echo ✓ JARVIS_Launcher.bat already exists
) else (
    echo ✗ JARVIS_Launcher.bat not found - this script should be run from the JARVIS directory
    pause
    exit /b 1
)

echo.
echo Creating desktop shortcut using PowerShell...
powershell -ExecutionPolicy Bypass -File "Create_JARVIS_Shortcut.ps1"

if errorlevel 1 (
    echo PowerShell method failed, trying VBScript method...
    cscript //nologo "Create_JARVIS_Shortcut.vbs"
)

echo.
echo ========================================
echo         SETUP COMPLETE!
echo ========================================
echo.
echo JARVIS has been set up as a desktop application!
echo.
echo What was created:
echo ✓ JARVIS_Launcher.bat - Main launcher script
echo ✓ JARVIS.lnk - Desktop shortcut (if creation succeeded)
echo.
echo To launch JARVIS:
echo 1. Double-click the "JARVIS" icon on your desktop
echo 2. Or run JARVIS_Launcher.bat from this folder
echo.
echo The launcher will:
echo • Check for Python installation
echo • Activate virtual environment if available
echo • Launch JARVIS with proper error handling
echo.
pause