@echo off
rem Start JARVIS in the background (tray icon, "Hey Jarvis" / Ctrl+Alt+J). No console window.
cd /d "%~dp0"
start "" ".venv\Scripts\pythonw.exe" -m jarvis --always-on
echo JARVIS is starting - look for the round icon near the clock (it may be under the ^ arrow).
timeout /t 3 >nul
