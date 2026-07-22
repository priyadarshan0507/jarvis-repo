@echo off
color 0A
cls

echo Packaging MARK XXXIX into a Windows app...

pushd "%~dp0"
if not exist "venv\Scripts\python.exe" (
    echo ❌ Virtual environment not found. Run setup_windows.bat first.
    pause
    popd
    exit /b 1
)

"%~dp0venv\Scripts\python.exe" -m pip install --upgrade pyinstaller
if %errorlevel% neq 0 (
    echo ❌ Failed to install PyInstaller.
    pause
    popd
    exit /b 1
)

echo ✅ PyInstaller installed

echo.
echo Generating app assets if needed...
if not exist "%~dp0face.png" (
    "%~dp0venv\Scripts\python.exe" "%~dp0generate_assets.py"
)
if not exist "%~dp0app_icon.ico" (
    "%~dp0venv\Scripts\python.exe" "%~dp0generate_assets.py"
)

echo.
echo Running PyInstaller...
"%~dp0venv\Scripts\python.exe" -m PyInstaller --clean --onedir --windowed --name MARK_XXXIX --icon "%~dp0app_icon.ico"^
    --add-data "config;config"^
    --add-data "core;core"^
    --add-data "memory;memory"^
    --add-data "face.png;."^
    --add-data "readme.md;."^
    main.py

if %errorlevel% neq 0 (
    echo ❌ Packaging failed.
    pause
    popd
    exit /b 1
)

echo.
echo ✅ Packaging complete!
if exist "dist\MARK_XXXIX" (
    echo The app is ready in dist\MARK_XXXIX
    echo Run dist\MARK_XXXIX\MARK_XXXIX.exe
) else (
    echo Packaging succeeded, but the dist folder was not found.
)

echo.
pause
popd
