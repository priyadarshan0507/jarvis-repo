#!/bin/bash
# MARK XXXIX - macOS/Linux Automated Setup

echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║          🤖 MARK XXXIX - Automated Setup                    ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

# Check if Python 3.11+ is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ ERROR: Python 3 is not installed"
    echo ""
    echo "Please install Python 3.11+ using:"
    echo "  macOS:  brew install python@3.12"
    echo "  Linux:  sudo apt-get install python3.12"
    echo ""
    exit 1
fi

python3 --version
echo "✅ Python detected"
echo ""

# Create virtual environment
echo "📦 Creating virtual environment..."
python3 -m venv venv

if [ $? -ne 0 ]; then
    echo "❌ Failed to create virtual environment"
    exit 1
fi
echo "✅ Virtual environment created"
echo ""

# Activate virtual environment
echo "🚀 Activating virtual environment..."
source venv/bin/activate
echo "✅ Virtual environment activated"
echo ""

# Upgrade pip
echo "📥 Upgrading pip..."
python -m pip install --upgrade pip setuptools wheel
echo "✅ pip upgraded"
echo ""

# Install requirements
echo "📚 Installing Python packages from requirements.txt..."
echo "This may take 3-5 minutes..."
echo ""
pip install -r requirements.txt

if [ $? -ne 0 ]; then
    echo "⚠️  Warning: Some packages may have failed to install"
    echo "Attempting to install critical packages individually..."
    pip install google-genai sounddevice playwright pyautogui
fi
echo "✅ Python packages installed"
echo ""

# Install Playwright browsers
echo "🌐 Installing Playwright browsers (Chrome, Firefox, Safari)..."
echo "This may take 5-10 minutes..."
echo ""
python -m playwright install

if [ $? -ne 0 ]; then
    echo "⚠️  Warning: Playwright browser installation had issues"
    echo "You may need to run: python -m playwright install chromium"
fi
echo "✅ Playwright browsers installed"
echo ""

# Create config directory if it doesn't exist
mkdir -p config
echo "✅ Config directory checked"
echo ""

# Check if api_keys.json exists
if [ ! -f "config/api_keys.json" ]; then
    echo "⚠️  IMPORTANT: API Key Configuration Required"
    echo ""
    echo "Creating template config/api_keys.json"
    echo ""
    
    cat > config/api_keys.json << 'APIKEY'
{
  "gemini_api_key": "YOUR_API_KEY_HERE"
}
APIKEY
    
    echo "✅ Template created at: config/api_keys.json"
    echo ""
    echo "📋 NEXT STEPS:"
    echo "1. Visit: https://aistudio.google.com/app/apikeys"
    echo "2. Sign in with your Google account"
    echo "3. Click 'Create API Key'"
    echo "4. Copy the API key"
    echo "5. Edit config/api_keys.json and replace 'YOUR_API_KEY_HERE' with your actual key"
    echo ""
else
    echo "✅ API configuration file found"
fi

echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║            ✅ SETUP COMPLETE!                               ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""
echo "📝 Configuration Checklist:"
echo "  ✓ Virtual environment created"
echo "  ✓ Python packages installed"
echo "  ✓ Playwright browsers installed"
echo ""
echo "🔑 Final Step - API Key Configuration:"
echo "  1. Open: config/api_keys.json"
echo "  2. Replace 'YOUR_API_KEY_HERE' with your Gemini API key"
echo "  3. Get your key from: https://aistudio.google.com/app/apikeys"
echo ""
echo "🚀 To start MARK XXXIX, run:"
echo "  python main.py"
echo ""
echo "💡 Note: Next time you run the program, activate venv with:"
echo "  source venv/bin/activate"
echo "  python main.py"
echo ""
