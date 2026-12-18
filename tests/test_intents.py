import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from jarvis.intents import parse


def test_open_app():
    i = parse("Jarvis, open Chrome")
    assert (i.action, i.arg) == ("open_app", "chrome")


def test_open_vscode():
    assert parse("open VS Code").arg == "code"


def test_open_site():
    assert parse("open youtube").action == "open_url"


def test_search():
    i = parse("search for best laptops under 50000")
    assert i.action == "web_search" and "laptops" in i.arg


def test_youtube_play():
    assert parse("play lofi beats on youtube").action == "youtube_play"


def test_volume_and_time():
    assert parse("volume up").action == "volume"
    assert parse("what time is it").action == "time"


def test_risky_close():
    i = parse("close chrome")
    assert i.action == "close_app" and i.risky


def test_chat_fallback():
    assert parse("explain quantum computing simply").action == "chat"


def test_please_suffix():
    assert parse("open Chrome please").arg == "chrome"
    assert parse("open VS Code please").arg == "code"


def test_hinglish():
    assert parse("Jarvis, Chrome kholo").arg == "chrome"
    assert parse("YouTube kholo").action == "open_url"
    assert parse("volume badhao") == parse("volume up")
    assert parse("volume kam karo").arg == "down"
    assert parse("time kya hai").action == "time"
    i = parse("Chrome band karo")
    assert i.action == "close_app" and i.risky
    assert "laptops" in parse("search karo best laptops").arg


def test_type_preserves_case():
    i = parse("type Hello, World!")
    assert i.action == "type_text" and i.arg == "Hello, World"
