"""Live terminal status: a spinner + coloured label so you always know what
JARVIS is doing (listening / recognising / thinking / speaking).

    with status("Thinking"):
        slow_call()
"""
import itertools
import os
import sys
import threading
import time
from contextlib import contextmanager

COLORS = {"Listening": "92", "Recognising": "96", "Thinking": "95",
          "Speaking": "94", "Loading": "93"}  # green, cyan, magenta, blue, yellow
FRAMES = "|/-\\"

if os.name == "nt":
    os.system("")  # enables ANSI colour codes in the Windows console

_lock = threading.Lock()
_subscribers = []


def subscribe(fn) -> None:
    """fn(state) is called on every state change, e.g. to recolour the tray icon.
    The state 'idle' means waiting for the wake word / hotkey."""
    _subscribers.append(fn)


def notify(state: str) -> None:
    for fn in list(_subscribers):
        try:
            fn(state)
        except Exception:
            pass


def _enabled() -> bool:
    return sys.stdout is not None and sys.stdout.isatty()


def label(state: str, frame: str = "", elapsed: float = 0.0) -> str:
    code = COLORS.get(state.split()[0], "97")
    tail = f" {elapsed:4.1f}s" if elapsed >= 1 else ""
    return f"\r\033[{code}m {frame} {state}...{tail}\033[0m\033[K"


@contextmanager
def status(state: str):
    """Show an animated status line while the block runs; clears it afterwards."""
    notify(state)
    if not _enabled():
        yield
        return
    stop = threading.Event()
    start = time.time()

    def spin():
        for frame in itertools.cycle(FRAMES):
            with _lock:
                sys.stdout.write(label(state, frame, time.time() - start))
                sys.stdout.flush()
            if stop.wait(0.12):
                break
        with _lock:
            sys.stdout.write("\r\033[K")
            sys.stdout.flush()

    t = threading.Thread(target=spin, daemon=True)
    t.start()
    try:
        yield
    finally:
        stop.set()
        t.join()
