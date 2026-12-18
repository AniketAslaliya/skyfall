"""Always-on JARVIS: starts at login, lives in the system tray, wakes on
"Hey Jarvis" or Ctrl+Alt+J, Ctrl+Alt+M mutes. Runs until you quit or shut down.

    python -m jarvis --always-on        (pythonw.exe for no console window)
"""
import os
import socket
import sys
import threading
import time
from pathlib import Path

from . import status as status_mod

LOG = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "jarvis-local" / "jarvis.log"
LOCK_PORT = 47123  # localhost-only port used as a "one JARVIS at a time" lock

STATE_COLORS = {"idle": (40, 200, 90), "muted": (130, 130, 130), "Listening": (0, 255, 120),
                "Recognising": (0, 200, 230), "Thinking": (200, 80, 230),
                "Speaking": (60, 120, 255), "Loading": (240, 190, 0)}


def _single_instance():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", LOCK_PORT))
    except OSError:
        return None
    return s  # keep a reference: the lock lasts as long as the process


def _log_to_file():
    """pythonw has no console; send prints to a log file you can open from the tray."""
    if sys.stdout is not None and sys.stdout.isatty():
        return
    LOG.parent.mkdir(parents=True, exist_ok=True)
    if LOG.exists() and LOG.stat().st_size > 1_000_000:
        LOG.unlink()
    f = open(LOG, "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stderr = f
    print(f"\n==== JARVIS started {time.ctime()} ====")


def beep(kind: str = "wake") -> None:
    try:
        import winsound
        if kind == "wake":
            winsound.Beep(988, 90)
            winsound.Beep(1319, 110)
        elif kind == "mute":
            winsound.Beep(440, 150)
        elif kind == "unmute":
            winsound.Beep(880, 150)
    except Exception:
        pass


def _icon_image(rgb):
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((4, 4, 60, 60), fill=(20, 20, 30, 255), outline=rgb, width=7)
    d.ellipse((24, 24, 40, 40), fill=rgb)
    return img


class Tray:
    def __init__(self, talk, muted, stop, hotkeys):
        import pystray
        self.pystray = pystray
        self.muted, self.stop = muted, stop
        talk_key, mute_key = hotkeys
        menu = pystray.Menu(
            pystray.MenuItem(f"Talk now ({talk_key})", lambda: talk.set(), default=True),
            pystray.MenuItem(f"Mute ({mute_key})", lambda: toggle_mute(muted),
                             checked=lambda _: muted.is_set()),
            pystray.MenuItem("Open log", lambda: os.startfile(LOG) if LOG.exists() else None),
            pystray.MenuItem("Quit JARVIS", self.quit))
        self.icon = pystray.Icon("jarvis", _icon_image(STATE_COLORS["Loading"]),
                                 "JARVIS - loading", menu)

    def set_state(self, state: str):
        key = "muted" if state == "idle" and self.muted.is_set() else state.split()[0]
        self.icon.icon = _icon_image(STATE_COLORS.get(key, STATE_COLORS["idle"]))
        self.icon.title = {"idle": "JARVIS - say \"Hey Jarvis\"",
                           "muted": "JARVIS - muted"}.get(key, f"JARVIS - {state}")

    def quit(self):
        self.stop.set()
        self.icon.stop()

    def run_in_thread(self):
        threading.Thread(target=self.icon.run, daemon=True).start()


def toggle_mute(muted: threading.Event):
    if muted.is_set():
        muted.clear()
        beep("unmute")
    else:
        muted.set()
        beep("mute")
    status_mod.notify("idle")


def run(config: dict, handle, make_listener, speaker) -> None:
    _log_to_file()
    lock = _single_instance()
    if lock is None:
        print("JARVIS is already running (see the tray icon).")
        return

    talk, muted, stop = threading.Event(), threading.Event(), threading.Event()
    talk_key = config.get("hotkey_talk", "ctrl+alt+j")
    mute_key = config.get("hotkey_mute", "ctrl+alt+m")
    tray = Tray(talk, muted, stop, (talk_key, mute_key))
    status_mod.subscribe(tray.set_state)
    tray.run_in_thread()

    try:
        import keyboard
        keyboard.add_hotkey(talk_key, talk.set)
        keyboard.add_hotkey(mute_key, lambda: toggle_mute(muted))
    except Exception as exc:
        print(f"Hotkeys unavailable ({exc}); use the tray menu or the wake word.")

    status_mod.notify("Loading")
    listener = make_listener()
    wake = None
    if config.get("wake_word", True):
        from .wake import WakeWord
        try:
            wake = WakeWord(config.get("wake_model", "hey_jarvis"),
                            config.get("wake_threshold", 0.5))
        except Exception as exc:
            print(f"Wake word unavailable ({exc}); hotkey only.")

    def voice_confirm(question: str) -> str:
        speaker.say(question + " Say yes or no.")
        beep("wake")
        return listener.listen(max_seconds=4)

    status_mod.notify("idle")
    speaker.say("JARVIS online." + (" Say hey Jarvis when you need me." if wake else ""))
    status_mod.notify("idle")

    from .wake import wait_for_trigger
    while not stop.is_set():
        try:
            if wake is None:  # hotkey-only mode
                if not talk.wait(0.5):
                    continue
                talk.clear()
                trigger = "hotkey"
            else:
                trigger = wait_for_trigger(wake, talk, stop, muted)
            if trigger == "stop":
                break
            beep("wake")
            text = listener.listen()
            if not text:
                status_mod.notify("idle")
                continue
            print(f"[{time.strftime('%H:%M:%S')}] You ({trigger}): {text}")
            if text.lower().strip(" .!") in ("exit", "quit", "goodbye jarvis"):
                speaker.say("I'm staying in the tray. Use Quit there to close me.")
            else:
                handle(text, speaker, confirm=voice_confirm)
        except Exception as exc:  # never let one failure kill the always-on loop
            print(f"Loop error: {type(exc).__name__}: {exc}")
            time.sleep(1)
        status_mod.notify("idle")
    print("JARVIS stopped.")
    os._exit(0)
