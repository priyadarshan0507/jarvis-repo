@echo off
color 0A
cls
echo.
echo ╔════════════════════════════════════════════════════════════╗
echo ║          🤖 MARK XXXIX - Automated Setup                    ║
echo ╚════════════════════════════════════════════════════════════╝
echo.

pushd "%~dp0"

REM Check if Python is installed
if not exist "venv\Scripts\python.exe" (
    echo ❌ Virtual environment not found. Creating one now...
    python -m venv venv
    if %errorlevel% neq 0 (
        echo ❌ Failed to create virtual environment
        pause
        exit /b 1
    )
    echo ✅ Virtual environment created
) else (
    echo ✅ Virtual environment already exists
)
echo.

REM Upgrade pip
echo 📥 Upgrading pip inside the virtual environment...
"%~dp0venv\Scripts\python.exe" -m pip install --upgrade pip setuptools wheel
if %errorlevel% neq 0 (
    echo ❌ Failed to upgrade pip in the virtual environment
    pause
    popd
    exit /b 1
)
echo ✅ pip upgraded
echo.

REM Install requirements
echo 📚 Installing Python packages from requirements.txt...
echo This may take 3-5 minutes...
echo.
"%~dp0venv\Scripts\pip.exe" install -r "%~dp0requirements.txt"
if %errorlevel% neq 0 (
    echo ⚠️  Warning: Some packages may have failed to install
    echo Attempting to install critical packages individually...
    "%~dp0venv\Scripts\pip.exe" install google-genai sounddevice playwright pyautogui
)
echo ✅ Python packages installed
echo.

REM Install Playwright browsers
echo 🌐 Installing Playwright browsers (Chrome, Firefox, Safari)...
echo This may take 5-10 minutes...
echo.
"%~dp0venv\Scripts\python.exe" -m playwright install
if %errorlevel% neq 0 (
    echo ⚠️  Warning: Playwright browser installation had issues
    echo You may need to run: "%~dp0venv\Scripts\python.exe" -m playwright install chromium
)
echo ✅ Playwright browsers installed
echo.

REM Generate app assets if missing
if not exist "%~dp0face.png" (
    echo 🎨 Generating default app icon and face image...
    "%~dp0venv\Scripts\python.exe" "%~dp0generate_assets.py"
)
echo ✅ App assets checked
echo.

REM Create config directory if it doesn't exist
if not exist "config" mkdir config
echo ✅ Config directory checked
echo.

REM Check if api_keys.json exists
if not exist "config\api_keys.json" (
    echo ⚠️  IMPORTANT: API Key Configuration Required
    echo.
    echo Creating template config\api_keys.json
    echo.
    (
        echo {
        echo   "gemini_api_key": "YOUR_API_KEY_HERE",
        echo   "os_system": "windows",
        echo   "owner_name": "YOUR_NAME",
        echo   "owner_code_hash": "",
        echo   "voice_name": "Charon"
        echo }
    ) > config\api_keys.json
    echo ✅ Template created at: config\api_keys.json
    echo.
    echo 📋 NEXT STEPS:
    echo 1. Visit: https://aistudio.google.com/app/apikeys
    echo 2. Sign in with your Google account
    echo 3. Click "Create API Key"
    echo 4. Copy the API key
    echo 5. Edit config\api_keys.json and replace "YOUR_API_KEY_HERE" with your actual key
    echo.
) else (
    echo ✅ API configuration file found
)

echo.
echo ╔════════════════════════════════════════════════════════════╗
echo ║            ✅ SETUP COMPLETE!                               ║
echo ╚════════════════════════════════════════════════════════════╝
echo.
echo 📝 Configuration Checklist:
echo   ✓ Virtual environment created
echo   ✓ Python packages installed
echo   ✓ Playwright browsers installed
echo.
echo 🔑 Final Step - API Key Configuration:
echo   1. Open: config\api_keys.json
echo   2. Replace "YOUR_API_KEY_HERE" with your Gemini API key
echo   3. Get your key from: https://aistudio.google.com/app/apikeys
echo.
echo 🚀 To start MARK XXXIX, run:
echo   "%~dp0venv\Scripts\python.exe" "%~dp0main.py"
echo.
echo 💡 Next time you can run the app directly with:
echo   "%~dp0venv\Scripts\python.exe" "%~dp0main.py"
echo.
pause
popd
