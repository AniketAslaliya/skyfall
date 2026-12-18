import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from jarvis import main, status
from jarvis.intents import describe, is_yes, parse


@pytest.mark.parametrize("answer", ["yes", "Yes.", "haan", "haan kar do", "ok", "y",
                                    "ji haan", "theek hai", "sure, go ahead"])
def test_yes(answer):
    assert is_yes(answer)


@pytest.mark.parametrize("answer", ["no", "nahi", "mat karo", "no, don't", "cancel", "",
                                    "what?", "haan nahi"])
def test_not_yes(answer):
    assert not is_yes(answer)


def test_describe():
    assert describe(parse("close chrome")) == "Should I close chrome?"
    assert describe(parse("lock the pc")) == "Should I lock the PC?"


class Quiet:
    def __init__(self):
        self.said = []

    def say(self, text):
        self.said.append(text)


def test_risky_needs_confirmation(monkeypatch):
    ran = []
    monkeypatch.setitem(main.tools.DISPATCH, "close_app", lambda a: ran.append(a) or "Closed.")
    asked = []
    sp = Quiet()
    assert main.handle("close chrome", sp, confirm=lambda q: asked.append(q) or "nahi") == "cancelled"
    assert ran == [] and asked == ["Should I close chrome?"]
    assert main.handle("Chrome band karo", sp, confirm=lambda q: "haan") == "Closed."
    assert ran == ["chrome"]


def test_confirm_returning_none_is_no(monkeypatch):
    monkeypatch.setitem(main.tools.DISPATCH, "lock", lambda a: "Locking.")
    assert main.handle("lock the pc", Quiet(), confirm=lambda q: None) == "cancelled"


def test_status_subscribers_get_states():
    seen = []
    status.subscribe(seen.append)
    try:
        with status.status("Thinking"):
            pass
        status.notify("idle")
    finally:
        status._subscribers.remove(seen.append)
    assert seen == ["Thinking", "idle"]


def test_wake_word_ignores_silence_and_noise():
    pytest.importorskip("openwakeword")
    from jarvis.wake import WakeWord, to_int16
    w = WakeWord()
    rng = np.random.default_rng(0)
    assert w.detect_in(np.zeros(16000 * 2, dtype=np.int16)) < 0.5
    assert w.detect_in(to_int16(rng.normal(0, 0.05, 16000 * 2))) < 0.5


def test_tray_icon_image():
    pytest.importorskip("PIL")
    from jarvis.background import STATE_COLORS, _icon_image
    assert _icon_image(STATE_COLORS["idle"]).size == (64, 64)
