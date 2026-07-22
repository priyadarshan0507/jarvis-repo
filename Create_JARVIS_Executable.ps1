# JARVIS Executable Creator
# Creates a standalone executable for JARVIS using PyInstaller

Write-Host "JARVIS Executable Creator" -ForegroundColor Cyan
Write-Host "=========================" -ForegroundColor Cyan
Write-Host ""

# Check if PyInstaller is installed
try {
    $pyinstallerVersion = python -c "import PyInstaller; print(PyInstaller.__version__)" 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ PyInstaller found (version $pyinstallerVersion)" -ForegroundColor Green
    } else {
        throw "PyInstaller not found"
    }
} catch {
    Write-Host "✗ PyInstaller not found" -ForegroundColor Red
    Write-Host ""
    Write-Host "To create a standalone JARVIS executable:" -ForegroundColor Yellow
    Write-Host "1. Install PyInstaller: pip install pyinstaller" -ForegroundColor Yellow
    Write-Host "2. Run this script again" -ForegroundColor Yellow
    Write-Host ""
    Read-Host "Press Enter to exit"
    exit 1
}

# Create executable
Write-Host ""
Write-Host "Creating JARVIS executable..." -ForegroundColor Yellow
Write-Host "This may take several minutes..." -ForegroundColor Yellow
Write-Host ""

$arguments = @(
    "--onefile",                    # Single executable file
    "--windowed",                   # No console window
    "--name=JARVIS",                # Executable name
    "--icon=jarvis_icon.ico",       # Icon (if available)
    "--add-data", "core;core",      # Include core directory
    "--add-data", "config;config",  # Include config directory
    "--hidden-import=google.genai",
    "--hidden-import=google.generativeai",
    "--hidden-import=sounddevice",
    "--hidden-import=pyqt6",
    "--hidden-import=tinydb",
    "main.py"                       # Main script
)

try {
    & python -m PyInstaller $arguments

    if ($LASTEXITCODE -eq 0) {
        Write-Host ""
        Write-Host "✓ JARVIS executable created successfully!" -ForegroundColor Green
        Write-Host "Location: dist\JARVIS.exe" -ForegroundColor Green
        Write-Host ""
        Write-Host "You can now run JARVIS.exe as a standalone application!" -ForegroundColor Green
        Write-Host "Copy it to your desktop or any convenient location." -ForegroundColor Green
    } else {
        throw "PyInstaller failed"
    }
} catch {
    Write-Host ""
    Write-Host "✗ Failed to create executable" -ForegroundColor Red
    Write-Host "Error: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host ""
Read-Host "Press Enter to exit"