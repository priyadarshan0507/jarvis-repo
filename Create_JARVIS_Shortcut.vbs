' JARVIS Shortcut Creator (VBScript)
' Creates a desktop shortcut for JARVIS

Set objShell = CreateObject("WScript.Shell")
Set objFSO = CreateObject("Scripting.FileSystemObject")
strDesktop = objShell.SpecialFolders("Desktop")
strShortcutPath = strDesktop & "\JARVIS.lnk"
strRoot = objFSO.GetParentFolderName(WScript.ScriptFullName)
strLauncher = strRoot & "\JARVIS_Launcher.vbs"

Set objShortcut = objShell.CreateShortcut(strShortcutPath)
objShortcut.TargetPath = objShell.ExpandEnvironmentStrings("%SystemRoot%") & "\System32\wscript.exe"
objShortcut.Arguments = """" & strLauncher & """"
objShortcut.WorkingDirectory = strRoot
objShortcut.Description = "Launch JARVIS AI Assistant"
objShortcut.IconLocation = "shell32.dll,13"
objShortcut.Save

MsgBox "JARVIS desktop shortcut created successfully!" & vbCrLf & vbCrLf & _
       "Location: " & strShortcutPath & vbCrLf & vbCrLf & _
       "You can now double-click the JARVIS icon on your desktop to launch the assistant.", _
       vbInformation, "JARVIS Setup Complete"