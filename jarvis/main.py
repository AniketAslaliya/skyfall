"""JARVIS Local entry point.

Usage:
  python -m jarvis                  push-to-talk voice loop
  python -m jarvis --text "open chrome"   one typed command (great for testing)
"""
import argparse
import json
from pathlib import Path

from . import brain, tools
from .intents import parse
from .tts import Speaker

CONFIG = json.loads((Path(__file__).parent.parent / "config.json").read_text())


def handle(text: str, speaker: Speaker, confirm=input) -> str:
    intent = parse(text)
    if intent.risky and CONFIG.get("confirm_risky", True):
        answer = confirm(f"JARVIS: Confirm {intent.action} {intent.arg}? (y/n) ")
        if answer.strip().lower() not in ("y", "yes"):
            speaker.say("Cancelled.")
            return "cancelled"
    try:
        if intent.action == "chat":
            reply = brain.ask(intent.arg, CONFIG["ollama_model"], CONFIG["ollama_url"],
                              keep_alive=CONFIG.get("ollama_keep_alive", "30m"),
                              num_ctx=CONFIG.get("ollama_num_ctx", 2048))
        else:
            reply = tools.DISPATCH[intent.action](intent.arg)
    except Exception as exc:  # one bad command must never kill JARVIS
        reply = f"That didn't work ({type(exc).__name__}). Try again?"
    speaker.say(reply)
    return reply


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", help="run one typed command and exit")
    args = ap.parse_args()
    speaker = Speaker(CONFIG.get("voice_rate", 175))

    if args.text:
        handle(args.text, speaker)
        return

    brain.warm_up(CONFIG["ollama_model"], CONFIG["ollama_url"],
                  CONFIG.get("ollama_keep_alive", "30m"), CONFIG.get("ollama_num_ctx", 2048))
    from .stt import Listener
    listener = Listener(CONFIG.get("whisper_model", "base"))
    speaker.say("JARVIS online. Press Enter and speak, or type a command. Say exit to quit.")
    while True:
        try:
            typed = input("\n[Enter = speak] > ").strip()
        except (KeyboardInterrupt, EOFError):
            speaker.say("Goodbye.")
            break
        text = typed or listener.listen()
        if not text:
            speaker.say("I didn't catch that.")
            continue
        print("You:", text)
        if text.lower().strip(".!") in ("exit", "quit", "bye", "goodbye"):
            speaker.say("Goodbye.")
            break
        handle(text, speaker)


if __name__ == "__main__":
    main()
