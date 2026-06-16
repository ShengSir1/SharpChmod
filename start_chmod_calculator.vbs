Option Explicit

Dim fso
Dim shell
Dim scriptDir
Dim appFile

Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")

scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
appFile = scriptDir & "\start_chmod_calculator.pyw"
shell.CurrentDirectory = scriptDir

If TryRun("pyw -3 " & Quote(appFile)) Then WScript.Quit
If TryRun("py -3 " & Quote(appFile)) Then WScript.Quit
If TryRun("pythonw " & Quote(appFile)) Then WScript.Quit
If TryRun("python " & Quote(appFile)) Then WScript.Quit

MsgBox "Cannot start the app. Please install Python 3 or add Python to PATH.", 48, "Startup failed"

Function Quote(value)
    Quote = Chr(34) & value & Chr(34)
End Function

Function TryRun(command)
    On Error Resume Next
    Err.Clear
    shell.Run command, 0, False
    TryRun = (Err.Number = 0)
    On Error GoTo 0
End Function
