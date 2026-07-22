# JARVIS Desktop Shortcut Creator
# Creates a desktop shortcut for JARVIS launcher

$WshShell = New-Object -comObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut("$([Environment]::GetFolderPath('Desktop'))\JARVIS.lnk")

# Set shortcut properties
$Shortcut.TargetPath = "$PSScriptRoot\JARVIS_Launcher.bat"
$Shortcut.WorkingDirectory = "$PSScriptRoot"
$Shortcut.Description = "Launch JARVIS AI Assistant"
$Shortcut.IconLocation = "shell32.dll,13"  # Robot icon

# Save the shortcut
$Shortcut.Save()

Write-Host "JARVIS desktop shortcut created successfully!"
Write-Host "Location: $([Environment]::GetFolderPath('Desktop'))\JARVIS.lnk"
Write-Host ""
Write-Host "You can now double-click the JARVIS icon on your desktop to launch the assistant."