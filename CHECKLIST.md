# 📋 Installation & Configuration Checklist

> Complete this checklist to ensure MARK XXXIX is ready to run

## ✅ System Requirements
- [ ] **OS**: Windows 10/11, macOS, or Linux
- [ ] **Python 3.11+** installed and in PATH
- [ ] **Microphone** connected and working
- [ ] **Speaker/Headphones** connected
- [ ] **Internet Connection** (at least 5 Mbps)
- [ ] **RAM**: 8GB+ available
- [ ] **Disk Space**: 2GB+ free

## ✅ Environment Setup
- [ ] Python virtual environment created: `python -m venv venv`
- [ ] Virtual environment activated: 
  - Windows: `venv\Scripts\activate`
  - macOS/Linux: `source venv/bin/activate`

## ✅ Dependencies Installation
- [ ] Ran: `pip install -r requirements.txt` (all packages installed)
- [ ] Ran: `python -m playwright install` (browser binaries downloaded)
- [ ] No major error messages during installation

## ✅ API Configuration
- [ ] Google account created or ready
- [ ] Visited: https://aistudio.google.com/app/apikeys
- [ ] Created API key
- [ ] File exists: `config/api_keys.json`
- [ ] API key pasted in `config/api_keys.json`
- [ ] File format is valid JSON (no syntax errors)

### Verify API Key Format:
```json
{
  "gemini_api_key": "AIzaSyDxxxxxxxxxxxxxxxxxxxx"
}
```

## ✅ System Audio Check
- [ ] Microphone permission granted to Python
- [ ] Microphone levels set correctly (not muted)
- [ ] Speaker/headphone volume at reasonable level
- [ ] No audio input/output issues

## ✅ Pre-Launch Verification

### Windows:
```bash
# Verify Python packages
python -c "import google.genai, sounddevice, playwright; print('✅ Packages OK')"

# Verify config file
type config\api_keys.json

# Check for errors
python main.py  # Do a quick 5-second test
```

### macOS/Linux:
```bash
# Verify Python packages
python -c "import google.genai, sounddevice, playwright; print('✅ Packages OK')"

# Verify config file
cat config/api_keys.json

# Check for errors
python main.py  # Do a quick 5-second test
```

## 🚀 Ready to Launch?

If all checkboxes above are ✅, you're ready:

```bash
python main.py
```

## 🆘 Troubleshooting During Verification

### ❌ "ModuleNotFoundError"
→ Install the missing package: `pip install google-genai`

### ❌ "API key not found error"
→ Verify `config/api_keys.json` exists and has correct format

### ❌ "Microphone not detected"
→ Check system audio settings and give permission

### ❌ "Connection error"
→ Check internet, restart router, verify VPN if in use

### ❌ "JSON Decode Error"
→ Check `config/api_keys.json` for syntax errors (extra brackets, missing quotes)

## 📞 Getting Help

If you're stuck after completing this checklist:

1. **Check README:** `readme.md`
2. **Check Setup Guide:** `SETUP_GUIDE.md`
3. **YouTube Setup Video:** [@FatihMakes](https://www.youtube.com/@FatihMakes)
4. **GitHub Issues:** Report problems in the repository

---

**You're all set! 🎉 Launch MARK XXXIX with: `python main.py`**
