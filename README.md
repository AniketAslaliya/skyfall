# JARVIS Local — your free, offline voice assistant for Windows

Say **"Jarvis, open Chrome"** and it happens. No API keys, no cost, no data leaves your laptop.

## How it works
```
Mic → faster-whisper small (speech-to-text, local, NVIDIA GPU if present)
    → rule parser (instant commands, no LLM needed)
    → Ollama local LLM (only for open-ended questions, optional)
    → Windows tools (open apps, URLs, volume, files, typing)
    → pyttsx3 / Piper (voice reply, local)
```

## Quick start (Windows)
1. Install Python 3.11+ from python.org (tick "Add to PATH").
2. Double-click `setup.bat` (creates venv, installs dependencies).
   If an NVIDIA GPU is found it also installs the CUDA libraries for fast speech recognition.
3. Double-click `mic-test.bat` first: say a few commands and check what JARVIS heard and
   how it parsed them. Nothing is executed in this mode.
4. Double-click `run.bat`. Stay quiet for 2 s while it measures room noise, then press
   **Enter**, speak, and JARVIS acts and replies.
   - Or type commands directly: `python -m jarvis --text "open notepad"`
5. Optional brain: install [Ollama](https://ollama.com), run `ollama pull llama3.2:3b`, then JARVIS answers general questions too (English or Hinglish). Without Ollama, all device commands still work.

The terminal always shows what JARVIS is doing with a live spinner:
**Listening → Recognising → Thinking → Speaking**.

## Tuning (`config.json`)
| Key | Default | Meaning |
|---|---|---|
| `whisper_model` | `small` | `base` writes Hindi in Urdu script; `small` is the minimum for Hinglish |
| `whisper_language` | `en` | `en` = Hinglish comes out in Roman letters ("Chrome kholo"), fastest. Empty = auto-detect |
| `whisper_prompt` | your phrases | vocabulary hint that fixes spellings (add app names you use) |
| `whisper_device` | `auto` | `auto` tries GPU then CPU; or `cuda` / `cpu` |
| `silence_threshold` | `0` | `0` = measure room noise at start. Set a number (e.g. `0.05`) to fix it |
| `ollama_model` | `llama3.2:3b` | far better Hinglish than qwen2.5:3b in testing |
| `ollama_num_ctx` | `2048` | keeps the 3B model 100% on a 4 GB GPU (~2x faster than 4096) |
| `ollama_keep_alive` | `30m` | how long the model stays loaded between questions |

## Commands that work out of the box
- "Open Chrome / VS Code / Notepad / Spotify / File Explorer / Calculator / Settings / Terminal / WhatsApp / Telegram / Discord / Word / Excel / PowerPoint" (+ any installed app by name, including Microsoft Store apps; unknown apps get "I couldn't find…")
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
- `jarvis/main.py` — entry point, push-to-talk loop, `--mic-test`
- `jarvis/stt.py` — faster-whisper transcription, noise calibration, GPU→CPU fallback
- `jarvis/status.py` — live terminal status spinner
- `jarvis/tts.py` — voice reply (pyttsx3, Piper-ready)
- `jarvis/brain.py` — Ollama client (optional)
- `jarvis/intents.py` — rule-based command parser (instant, offline)
- `jarvis/tools.py` — Windows actions (allowlist)
- `config.json` — model, voice, wake word settings
- `tests/` — `python -m pytest tests -q`

## Roadmap ideas
Wake word (openwakeword), screen understanding (vision model), Gmail/Calendar tools, hand-gesture mouse, HUD overlay, memory.
