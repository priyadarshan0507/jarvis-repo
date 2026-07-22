@echo off
color 0A
cls

echo --------------------------------------------------
echo      MARK XXXIX Windows Installer Builder
echo --------------------------------------------------

echo.
if not exist "venv\Scripts\python.exe" (
    echo ❌ Virtual environment not found. Run setup_windows.bat first.
    pause
    exit /b 1
)

echo ✅ Virtual environment found

echo.
echo Generating app assets if needed...
"%~dp0venv\Scripts\python.exe" "%~dp0generate_assets.py"

echo.
echo Building application bundle with package_windows.bat...
call "%~dp0package_windows.bat"
if %errorlevel% neq 0 (
    echo ❌ Packaging failed. Fix the errors above before building installer.
    pause
    exit /b 1
)

echo.
if not exist "dist\MARK_XXXIX" (
    echo ❌ Packaged app folder not found. Ensure package_windows.bat created dist\MARK_XXXIX.
    pause
    exit /b 1
)

echo Checking for NSIS...
where makensis >nul 2>nul
if %errorlevel% neq 0 (
    echo ⚠️  NSIS not found in PATH.
    echo Install NSIS from https://nsis.sourceforge.io/Download and add makensis to PATH.
    echo Then run this script again.
    pause
    exit /b 1
)

echo ✅ NSIS found

echo.
echo Creating installer...
makensis "%~dp0MARK_XXXIX_installer.nsi"
if %errorlevel% neq 0 (
    echo ❌ Installer creation failed.
    pause
    exit /b 1
)

echo.
echo ✅ Installer created successfully!
echo Run "dist\MARK_XXXIX_Installer.exe" to install MARK XXXIX.
pause
