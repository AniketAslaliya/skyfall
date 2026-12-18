"""JARVIS Local entry point.

Usage:
  python -m jarvis                        push-to-talk voice loop
  python -m jarvis --text "open chrome"   one typed command (great for testing)
  python -m jarvis --mic-test             speak; shows what was heard + parsed, runs nothing
"""
import argparse
import json
import time
from pathlib import Path

from . import brain, tools
from .intents import parse
from .status import status
from .tts import Speaker

CONFIG = json.loads((Path(__file__).parent.parent / "config.json").read_text())

DEFAULT_PROMPT = ("Jarvis, Chrome kholo. WhatsApp kholo. Volume badhao. Time kya hai. "
                  "Open VS Code. Search karo.")


def handle(text: str, speaker: Speaker, confirm=input) -> str:
    intent = parse(text)
    if intent.risky and CONFIG.get("confirm_risky", True):
        answer = confirm(f"JARVIS: Confirm {intent.action} {intent.arg}? (y/n) ")
        if answer.strip().lower() not in ("y", "yes"):
            speaker.say("Cancelled.")
            return "cancelled"
    try:
        if intent.action == "chat":
            with status("Thinking"):
                reply = brain.ask(intent.arg, CONFIG["ollama_model"], CONFIG["ollama_url"],
                                  keep_alive=CONFIG.get("ollama_keep_alive", "30m"),
                                  num_ctx=CONFIG.get("ollama_num_ctx", 2048))
        else:
            reply = tools.DISPATCH[intent.action](intent.arg)
    except Exception as exc:  # one bad command must never kill JARVIS
        reply = f"That didn't work ({type(exc).__name__}). Try again?"
    speaker.say(reply)
    return reply


def make_listener():
    from .stt import Listener
    with status("Loading speech recognition"):
        listener = Listener(CONFIG.get("whisper_model", "small"),
                            device=CONFIG.get("whisper_device", "auto"),
                            language=CONFIG.get("whisper_language") or None,
                            prompt=CONFIG.get("whisper_prompt", DEFAULT_PROMPT))
    if CONFIG.get("silence_threshold"):
        listener.silence_threshold = CONFIG["silence_threshold"]
    else:
        print("Measuring room noise - stay quiet for 2 seconds...")
        noise = listener.calibrate()
        print(f"Room noise {noise:.4f} -> speech threshold {listener.silence_threshold}")
    return listener


def mic_test() -> None:
    """Tune voice recognition: shows transcript, parsed intent and timing. Runs nothing."""
    listener = make_listener()
    print("\nMic test: press Enter, say a command. Nothing is executed. Ctrl+C to stop.")
    while True:
        try:
            input("\n[Enter = speak] > ")
        except (KeyboardInterrupt, EOFError):
            break
        audio = listener.record()
        if audio is None:
            print("Heard nothing above the threshold - speak louder or lower silence_threshold.")
            continue
        t = time.time()
        text = listener.transcribe(audio)
        i = parse(text)
        print(f"Heard:   {text!r}  ({len(audio) / 16000:.1f}s audio, recognised in "
              f"{time.time() - t:.2f}s)")
        print(f"Intent:  {i.action} {i.arg!r}{'  [asks confirmation]' if i.risky else ''}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", help="run one typed command and exit")
    ap.add_argument("--mic-test", action="store_true",
                    help="check voice recognition without running commands")
    args = ap.parse_args()
    speaker = Speaker(CONFIG.get("voice_rate", 175))

    if args.text:
        handle(args.text, speaker)
        return

    brain.warm_up(CONFIG["ollama_model"], CONFIG["ollama_url"],
                  CONFIG.get("ollama_keep_alive", "30m"), CONFIG.get("ollama_num_ctx", 2048))
    if args.mic_test:
        mic_test()
        return

    listener = make_listener()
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
