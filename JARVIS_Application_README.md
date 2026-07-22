# JARVIS Desktop Application Setup

## 🚀 Quick Setup

### Option 1: Automated Setup (Recommended)
1. Double-click `Setup_JARVIS_Application.bat`
2. The script will create a desktop shortcut automatically

### Option 2: Manual Setup
1. Right-click on `JARVIS_Launcher.bat`
2. Select "Create shortcut"
3. Move the shortcut to your desktop
4. Rename it to "JARVIS" (optional)

### Option 3: PowerShell Method
1. Right-click `Create_JARVIS_Shortcut.ps1`
2. Select "Run with PowerShell"
3. Desktop shortcut will be created automatically

---

## 📁 Files Created

### JARVIS_Launcher.bat
- **Purpose**: Main launcher script
- **Features**:
  - Checks for Python installation
  - Activates virtual environment automatically
  - Provides error handling and user feedback
  - Keeps console window open on errors

### Desktop Shortcuts
- **JARVIS.lnk**: Desktop shortcut created by setup scripts
- **Icon**: Uses Windows robot icon (shell32.dll,13)
- **Target**: Points to JARVIS_Launcher.bat

---

## 🎯 How to Use

### Launch JARVIS
1. **Double-click** the "JARVIS" icon on your desktop
2. **Or run** `JARVIS_Launcher.bat` from the JARVIS folder

### What Happens When You Launch
1. Console window opens with JARVIS branding
2. Python installation is verified
3. Virtual environment is activated (if available)
4. JARVIS starts with full UI and voice capabilities
5. Console shows status and any error messages

---

## 🔧 Customization Options

### Change Icon
To use a custom JARVIS icon:
1. Find or create a JARVIS icon (.ico file)
2. Right-click the desktop shortcut
3. Select "Properties"
4. Click "Change Icon"
5. Browse to your icon file

### Change Startup Directory
To change where JARVIS starts:
1. Right-click the desktop shortcut
2. Select "Properties"
3. Modify the "Start in" field
4. Click "OK"

---

## 🛠️ Troubleshooting

### "Python is not installed" Error
- Install Python from python.org
- Make sure "Add Python to PATH" was checked during installation
- Restart your computer

### "Virtual environment not found" Message
- This is normal if you don't have a virtual environment
- JARVIS will use system Python instead
- To create a virtual environment: `python -m venv venv`

### Shortcut Creation Failed
- Try running the setup script as Administrator
- Use the manual method (right-click → Create shortcut)
- Check that the batch files are in the correct location

### JARVIS Won't Start
- Check the console window for error messages
- Verify all required dependencies are installed
- Run `pip install -r requirements.txt` if needed

---

## 📋 System Requirements

- **Windows 10/11**
- **Python 3.8+** installed and in PATH
- **Required dependencies** (install with `pip install -r requirements.txt`)
- **Microphone** (for voice input)
- **Speakers/Headphones** (for voice output)

---

## 🎨 Advanced Setup

### Create Start Menu Shortcut
1. Copy the desktop shortcut
2. Navigate to: `%APPDATA%\Microsoft\Windows\Start Menu\Programs`
3. Paste the shortcut there
4. JARVIS will appear in Start Menu

### Pin to Taskbar
1. Right-click the desktop shortcut
2. Select "Pin to taskbar"
3. JARVIS icon will appear on your taskbar

### Create Keyboard Shortcut
1. Right-click the desktop shortcut
2. Select "Properties"
3. In the "Shortcut key" field, press your desired key combination
4. Click "OK"

---

## 📞 Support

If you encounter issues:
1. Check the console output for error messages
2. Verify Python installation: `python --version`
3. Check dependencies: `pip list`
4. Review the troubleshooting section above

---

**🎉 Enjoy your JARVIS desktop application!**
