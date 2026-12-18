@echo off
echo Setting up JARVIS Local...
python -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
where nvidia-smi >nul 2>nul && (
  echo NVIDIA GPU found - installing GPU speech libraries...
  pip install -r requirements-gpu.txt
)
echo.
echo Done. Optional brain: install Ollama from https://ollama.com and run: ollama pull llama3.2:3b
echo Test your mic with mic-test.bat, then start JARVIS with run.bat
pause
