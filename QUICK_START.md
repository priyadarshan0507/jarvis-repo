# ⚡ QUICK START - 5 MINUTES TO RUNNING

## 🔥 For The Impatient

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

# 5. Edit config/api_keys.json with your key and your name

# 6. RUN IT!
python main.py

# Optional: Use the prepared launcher scripts
setup_windows.bat
run_windows.bat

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
