@echo off
echo Setting up JARVIS Local...
python -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
echo.
echo Done. Optional: install Ollama from https://ollama.com and run: ollama pull qwen2.5:3b
echo Start JARVIS with run.bat
pause
