Option Explicit
Dim fs, sh, base, py, shortcut
Set fs = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
base = fs.GetParentFolderName(WScript.ScriptFullName)
py = base & "\.venv\Scripts\pythonw.exe"
If Not fs.FileExists(py) Then
    MsgBox "Extract the entire project and run setup.cmd first.", 48, "PulsePC"
    WScript.Quit 1
End If
Set shortcut = sh.CreateShortcut(sh.SpecialFolders("Desktop") & "\PulsePC.lnk")
shortcut.TargetPath = py
shortcut.Arguments = Chr(34) & base & "\launch.pyw" & Chr(34)
shortcut.WorkingDirectory = base
shortcut.Save
sh.Run Chr(34) & py & Chr(34) & " " & shortcut.Arguments, 1, False
