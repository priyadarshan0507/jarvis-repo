# 🚀 MARK XXXIX - Complete Setup Guide

## Prerequisites
- **OS:** Windows 10/11, macOS, or Linux
- **Python:** 3.11+ (recommended 3.12)
- **Microphone:** Required for voice interaction
- **API Key:** Free Google Gemini API key
- **RAM:** 8GB+ recommended

---

## Step 1: Get Python 3.11+

### Windows:
1. Download from [python.org](https://www.python.org/downloads/)
2. During installation, **CHECK** "Add Python to PATH"
3. Click "Install Now"

### macOS:
```bash
brew install python@3.12
```

### Linux (Ubuntu/Debian):
```bash
sudo apt-get update
sudo apt-get install python3.12 python3.12-venv python3-pip
```

---

## Step 2: Clone or Download the Project

```bash
git clone https://github.com/FatihMakes/Mark-XXXIX.git
cd Mark-XXXIX
```

Or download the ZIP file and extract it.

---

## Step 3: Create Virtual Environment (Optional but Recommended)

### Windows:
```bash
python -m venv venv
venv\Scripts\activate
```

### macOS/Linux:
```bash
python3 -m venv venv
source venv/bin/activate
```

---

## Step 4: Install Dependencies

Run this command in the project directory:

```bash
pip install -r requirements.txt
```

> Windows users now also have a launcher: `run_windows.bat`.
> After setup, just double-click `run_windows.bat` to start the app.

This installs:
- ✅ sounddevice - Audio input/output
- ✅ google-genai - Gemini Live API
- ✅ playwright - Web browser automation
- ✅ pyautogui - Computer control
- ✅ opencv-python - Computer vision
- ✅ And 15+ other packages

**⏱️ This may take 2-5 minutes depending on your internet speed.**

---

## Step 5: Install Playwright Browsers

```bash
python -m playwright install
```

This downloads Chrome, Firefox, and Safari binaries (~500MB total).

---

## Step 6: Convert MARK into an App

If you want a self-contained desktop app, use PyInstaller after setup.

### Windows:
```batch
package_windows.bat
```

### macOS/Linux:
```bash
bash package_unix.sh
```

The packaged app is created in the `dist/MARK_XXXIX` folder.

If you want a single-click launch, use `run_windows.bat` on Windows.

### New assistant convenience tools
- The app now supports a system tray launcher.
- Closing the window keeps MARK running in the tray.
- Use the tray menu to run a daily health check.
- You can also create a desktop shortcut or enable auto-start.

---

## Step 7: Get Your Free Gemini API Key

### ⚠️ **CRITICAL STEP - DO NOT SKIP**

1. **Go to:** https://aistudio.google.com/app/apikeys
2. **Sign in with your Google account** (free)
3. **Click "Create API Key"**
4. **Copy the API key** (long string starting with `AI...`)
5. **Keep it secure** — don't share it

---

## Step 7: Configure API Key

### Create config/api_keys.json

Create a new file: `config/api_keys.json`

```json
{
  "gemini_api_key": "YOUR_API_KEY_HERE"
}
```

Replace `YOUR_API_KEY_HERE` with your actual API key from Step 6.

**File location must be:** `config/api_keys.json`

### Example:
```json
{
  "gemini_api_key": "AIzaSyDxxx_your_actual_key_xxxxx"
}
```

---

## Step 8: Check System Requirements (Windows Only)

MARK requires some Windows-specific features:

```bash
python -c "import win10toast, pycaw, pywinauto; print('✅ All Windows modules ready')"
```

If there are errors, run:
```bash
pip install win10toast pycaw pywinauto
```

---

## Step 9: Run MARK XXXIX

```bash
python main.py
```

You should see:
- A GUI window with MARK's face
- **Status: "LISTENING"**
- Your microphone should activate

### First Run Checklist:
- ✅ Microphone working
- ✅ Speaker working
- ✅ Internet connection active
- ✅ API_KEY configured

---

## 🔥 Troubleshooting

### Issue: "ModuleNotFoundError"
**Solution:** Install the missing module
```bash
pip install [module_name]
```

### Issue: "API Key not found"
**Solution:** Make sure `config/api_keys.json` exists and has correct format
```bash
type config/api_keys.json
```

### Issue: "No microphone detected"
**Solution:** Check your system audio settings and grant microphone permissions

### Issue: "Playwright install fails"
**Solution:** Run separately
```bash
pip install --upgrade playwright
python -m playwright install chromium
```

### Issue: "Connection error on startup"
**Solution:** 
- Check internet connection
- Verify API key is valid at https://aistudio.google.com/app/apikeys
- Try disabling VPN

### Issue: "Slow response times"
**Solution:** 
- Close unnecessary applications
- Check internet speed (need 5+ Mbps)
- Restart the application

---

## 📋 Full Installation Script

Save this as `install.bat` (Windows) or `install.sh` (macOS/Linux):

### Windows (install.bat):
```batch
@echo off
echo 🔧 Installing MARK XXXIX...
python -m venv venv
call venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
python -m playwright install
echo ✅ Installation complete! Run: python main.py
pause
```

### macOS/Linux (install.sh):
```bash
#!/bin/bash
echo "🔧 Installing MARK XXXIX..."
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
python -m playwright install
echo "✅ Installation complete! Run: python main.py"
```

---

## 🎯 Quick Reference

| Command | Purpose |
|---------|---------|
| `pip install -r requirements.txt` | Install Python packages |
| `python -m playwright install` | Install browsers |
| `python main.py` | Run MARK |
| `python -m pip list` | View installed packages |
| `python -m pip install --upgrade [package]` | Update a package |

---

## 📞 Need Help?

- 📺 **YouTube:** [@FatihMakes](https://www.youtube.com/@FatihMakes)
- 🔗 **GitHub Issues:** Report bugs in the repository

---

## ✨ You're Ready!

Once setup is complete:

1. Keep a microphone connected
2. Have the Gemini API key ready
3. Run `python main.py`
4. Start talking to MARK!

```
"What's the weather?"
"Send a message to John"
"Show me the trending videos"
"Take a screenshot"
```

---

**Happy computing! 🤖**
