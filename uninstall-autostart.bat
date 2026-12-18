@echo off
rem Stop JARVIS from starting at login (does not stop a running JARVIS - use Quit in the tray).
del "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\JARVIS.lnk" 2>nul && echo Autostart removed. || echo Autostart was not installed.
pause
