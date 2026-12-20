' Starts JARVIS from an installed project environment.
Option Explicit

Dim shell, fso, root, pythonwExe, candidateWindowedExe, command
Dim envNames, envName, result
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

root = fso.GetParentFolderName(WScript.ScriptFullName)
shell.CurrentDirectory = root
envNames = Array("venv", "env", ".venv", ".jarvis-venv")

For Each envName In envNames
    candidateWindowedExe = root & "\" & envName & "\Scripts\pythonw.exe"
    If fso.FileExists(candidateWindowedExe) Then
        command = """" & candidateWindowedExe & """ -c ""import google.genai, google.generativeai, sounddevice, PyQt6"""
        On Error Resume Next
        result = shell.Run(command, 0, True)
        If Err.Number = 0 And result = 0 Then
            pythonwExe = candidateWindowedExe
            On Error GoTo 0
            Exit For
        End If
        Err.Clear
        On Error GoTo 0
    End If
Next

If pythonwExe = "" Then
    MsgBox "JARVIS could not find a working Python environment with its voice dependencies." & vbCrLf & _
           "Run setup_windows.bat, then create the desktop shortcut again.", _
           vbExclamation, "JARVIS Launch Error"
Else
    command = """" & pythonwExe & """ """ & root & "\main.py"""
    On Error Resume Next
    shell.Run command, 0, False
    If Err.Number <> 0 Then
        MsgBox "JARVIS could not start: " & Err.Description, vbCritical, "JARVIS Launch Error"
    End If
    On Error GoTo 0
End If

Set fso = Nothing
Set shell = Nothing
