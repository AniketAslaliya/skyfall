@echo off
rem Start JARVIS automatically every time you log in to Windows.
cd /d "%~dp0"
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Startup')+'\JARVIS.lnk'); $s.TargetPath='%~dp0.venv\Scripts\pythonw.exe'; $s.Arguments='-m jarvis --always-on'; $s.WorkingDirectory='%~dp0'; $s.Description='JARVIS Local voice assistant'; $s.Save()"
if errorlevel 1 (echo Failed to create the startup shortcut.) else (echo Done. JARVIS will start automatically when you log in. Run uninstall-autostart.bat to undo.)
pause
