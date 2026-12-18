# JARVIS Local — your free, offline voice assistant for Windows

Say **"Jarvis, open Chrome"** and it happens. No API keys, no cost, no data leaves your laptop.

## How it works
```
Mic → faster-whisper (speech-to-text, local)
    → rule parser (instant commands, no LLM needed)
    → Ollama local LLM (only for open-ended questions, optional)
    → Windows tools (open apps, URLs, volume, files, typing)
    → pyttsx3 / Piper (voice reply, local)
```

## Quick start (Windows)
1. Install Python 3.11+ from python.org (tick "Add to PATH").
2. Double-click `setup.bat` (creates venv, installs dependencies).
3. Double-click `run.bat`. Press **Enter**, speak your command, JARVIS acts and replies.
   - Or type commands directly: `python -m jarvis --text "open notepad"`
4. Optional brain: install [Ollama](https://ollama.com), run `ollama pull qwen2.5:3b`, then JARVIS answers general questions too. Without Ollama, all device commands still work.

## Commands that work out of the box
- "Open Chrome / VS Code / Notepad / Spotify / File Explorer / Calculator / Settings / Terminal / WhatsApp / Telegram / Discord / Word / Excel / PowerPoint" (+ any installed app by name)
- "Open youtube.com" / "Search for lofi music" / "Play lofi on YouTube"
- "Volume up / down / mute" · "Screenshot" · "Lock the PC" (asks first)
- "What time is it" · "Battery status" · "System info"
- "Type hello world" · "Press enter"
- "Close Chrome" (asks confirmation first)
- Hinglish works too: "Chrome kholo", "volume badhao / kam karo",
  "Chrome band karo", "time kya hai", "search karo …"
- Anything else → local LLM answer (if Ollama running)

## Safety
- Destructive/risky actions (close app, lock, shutdown) ask for confirmation.
- No arbitrary shell execution from voice. Tools are an allowlist in `jarvis/tools.py` — add your own there.
- Everything local: Whisper, Ollama, TTS run on your machine.

## Wake word (phase 2, not wired up yet)
Hands-free "Hey Jarvis" via openwakeword is the next phase — the
`"wake_word"` flag in `config.json` is reserved for it and does nothing yet.
For now it's push-to-talk: press Enter, speak, recording stops on silence.

## Project structure
- `jarvis/main.py` — entry point, push-to-talk loop
- `jarvis/stt.py` — faster-whisper transcription
- `jarvis/tts.py` — voice reply (pyttsx3, Piper-ready)
- `jarvis/brain.py` — Ollama client (optional)
- `jarvis/intents.py` — rule-based command parser (instant, offline)
- `jarvis/tools.py` — Windows actions (allowlist)
- `config.json` — model, voice, wake word settings
- `tests/` — parser tests: `python -m pytest tests -q`

## Roadmap ideas
Wake word (openwakeword), screen understanding (vision model), Gmail/Calendar tools, hand-gesture mouse, HUD overlay, memory.
