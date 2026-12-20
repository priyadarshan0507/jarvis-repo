# JARVIS Desktop Shortcut Creator
# Creates a desktop shortcut for JARVIS launcher

$WshShell = New-Object -comObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut("$([Environment]::GetFolderPath('Desktop'))\JARVIS.lnk")

# Set shortcut properties
$Shortcut.TargetPath = Join-Path $env:SystemRoot "System32\wscript.exe"
$Shortcut.Arguments = "`"$PSScriptRoot\JARVIS_Launcher.vbs`""
$Shortcut.WorkingDirectory = "$PSScriptRoot"
$Shortcut.Description = "Launch JARVIS AI Assistant"
$iconPath = Join-Path $PSScriptRoot "app_icon.ico"
if (Test-Path $iconPath) {
    $Shortcut.IconLocation = "$iconPath,0"
} else {
    $Shortcut.IconLocation = "shell32.dll,13"
}
$Shortcut.WindowStyle = 1

# Save the shortcut
$Shortcut.Save()

Write-Host "JARVIS desktop shortcut created successfully!"
Write-Host "Location: $([Environment]::GetFolderPath('Desktop'))\JARVIS.lnk"
Write-Host ""
Write-Host "You can now double-click the JARVIS icon on your desktop to launch the assistant."