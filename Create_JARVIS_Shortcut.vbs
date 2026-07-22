' JARVIS Shortcut Creator (VBScript)
' Creates a desktop shortcut for JARVIS

Set objShell = CreateObject("WScript.Shell")
strDesktop = objShell.SpecialFolders("Desktop")
strShortcutPath = strDesktop & "\JARVIS.lnk"

Set objShortcut = objShell.CreateShortcut(strShortcutPath)
objShortcut.TargetPath = WScript.ScriptFullName
objShortcut.TargetPath = Replace(objShortcut.TargetPath, WScript.ScriptName, "JARVIS_Launcher.bat")
objShortcut.WorkingDirectory = Replace(objShortcut.TargetPath, "JARVIS_Launcher.bat", "")
objShortcut.Description = "Launch JARVIS AI Assistant"
objShortcut.IconLocation = "shell32.dll,13"
objShortcut.Save

MsgBox "JARVIS desktop shortcut created successfully!" & vbCrLf & vbCrLf & _
       "Location: " & strShortcutPath & vbCrLf & vbCrLf & _
       "You can now double-click the JARVIS icon on your desktop to launch the assistant.", _
       vbInformation, "JARVIS Setup Complete"