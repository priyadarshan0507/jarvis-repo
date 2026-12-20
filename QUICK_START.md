# ⚡ QUICK START - 5 MINUTES TO RUNNING

## 🔥 For The Impatient

> JARVIS is a Python/PyQt desktop app, not a Node.js project. From the repository root, run `python main.py` or `run_windows.bat`; `npm run` has no root `package.json` to read.

### Windows - Copy & Paste These:

```powershell
# 1. Create environment
python -m venv venv

# 2. Activate it
venv\Scripts\activate

# 3. Install everything
pip install -r requirements.txt
python -m playwright install

# 4. Get API key from: https://aistudio.google.com/app/apikeys

# 5. Set GEMINI_API_KEY, or edit config/api_keys.json with your key

# 6. RUN IT!
python main.py

# Optional: Use the prepared launcher scripts
setup_windows.bat
run_windows.bat

The desktop shortcut creator places `JARVIS.lnk` on your Windows Desktop,
uses the bundled `app_icon.ico`, and starts JARVIS without Visual Studio Code
or a terminal window:

```powershell
powershell -ExecutionPolicy Bypass -File .\Create_JARVIS_Shortcut.ps1
```

# Optional: Build a Windows installer
installer_windows.bat
```

> Note: On first start the app will ask for your private access code. This protects the assistant so it only starts for you.

---

## Package as a standalone app

### Windows
```batch
package_windows.bat
```

### Windows Installer
```batch
installer_windows.bat
```

### macOS/Linux
```bash
bash package_unix.sh
```

Then run the executable from `dist/MARK_XXXIX`.

---

## New Convenience Features

- The app now supports a system tray launcher.
- Close the window and MARK will stay running in the tray.
- Use the tray menu to run a daily health check or create a desktop shortcut.
- Use `computer_settings` actions like `desktop_shortcut`, `enable_autostart`, and `daily_health_check`.

---

### macOS/Linux - Copy & Paste These:

```bash
# 1. Create environment
python3 -m venv venv

# 2. Activate it
source venv/bin/activate

# 3. Install everything
pip install -r requirements.txt
python -m playwright install

# 4. Get API key from: https://aistudio.google.com/app/apikeys

# 5. Edit config/api_keys.json with your key

# 6. RUN IT!
python main.py
```

---

## 📍 The ONE Thing You MUST Do

Edit `config/api_keys.json` with YOUR key:

```json
{
  "gemini_api_key": "AIzaSyD_YOUR_ACTUAL_KEY_HERE_copy_and_paste"
}
```

**Get key from:** https://aistudio.google.com/app/apikeys

You can also set the key for the current Windows terminal session:

```powershell
$env:GEMINI_API_KEY = "your-key"
```s

To keep JARVIS speaking one language, add a preferred language to
`config/api_keys.json`:

```json
{
  "preferred_language": "English"
}
```

Replace `English` with the language you want, for example `Hindi`, `Tamil`, or
`English`. Restart JARVIS after changing this setting.s

File monitoring is opt-in. Add `file_monitor_enabled` and explicit
`monitor_roots` to `config/api_keys.json`; JARVIS logs file names and change
types without reading or uploading file contents:

```json
{
  "file_monitor_enabled": true,
  "monitor_roots": [
    "C:\\Users\\YourName\\Documents",
    "C:\\Users\\YourName\\Desktop"
  ]
}
```s

JARVIS stores conversations, preferences, reminders, and unfinished jobs in
`data/jarvis.db`. When you start it on a later day, it loads that database and
opens with a short returning-user check-in. It will mention unfinished jobs and
ask which one to handle first; it will not mark work complete without a tool
result. Keep the application configured to start with Windows if you want this
check-in every day.s

You can give file and coding work conversationally. For example: “Find my CSA
minutes,” “Read the latest meeting notes,” “Create an agenda in Documents,”
“Fix the error in this project,” or “Run the tests.” JARVIS routes these to the
file or code tools and reports the actual result. It asks before destructive,
ambiguous, or potentially unsafe actions.s

The UI also includes quick actions for your daily briefing, pending tasks, and
CSA secretary priorities, plus microphone mute and fullscreen controls.s

---

## ✅ That's It!

Once running you'll see:
- A GUI window with MARK's face
- "LISTENING" status
- Ready for voice commands

Try saying:
- "What's the weather?"
- "Open Chrome"
- "Take a screenshot"

---

## 🆘 If Something Breaks

1. **Missing module?** → `pip install [module_name]`
2. **404 API error?** → Check your key in `config/api_keys.json`
3. **No audio?** → Check Windows settings & permissions
4. **Slow?** → Close other apps, check internet

---

## 📚 Full Guides Available

- `SETUP_GUIDE.md` - Detailed walkthrough
- `CHECKLIST.md` - Verification checklist
- `INSTALL_SUMMARY.md` - Complete reference
- `readme.md` - Project overview

---

**Your setup files are ready. Go get that API key! 🔑**
