"""Windows actions. Allowlist only - no arbitrary shell from voice."""
import os
import subprocess
import webbrowser
from datetime import datetime
from pathlib import Path
from urllib.parse import quote_plus


def open_app(name: str) -> str:
    folders = {"downloads": Path.home() / "Downloads", "documents": Path.home() / "Documents"}
    try:
        if name in folders:
            os.startfile(folders[name])  # noqa: S606 - Windows only
        elif name.endswith(":"):
            os.startfile(name)
        else:
            # 'start' resolves installed apps / App Paths on Windows
            subprocess.Popen(["cmd", "/c", "start", "", name], shell=False)
        return f"Opening {name}."
    except Exception:
        return f"I couldn't open {name}. Is it installed?"


def close_app(name: str) -> str:
    exe = name if name.endswith(".exe") else name + ".exe"
    r = subprocess.run(["taskkill", "/IM", exe], capture_output=True, text=True)
    return f"Closed {name}." if r.returncode == 0 else f"{name} doesn't seem to be running."


def open_url(url: str) -> str:
    webbrowser.open(url)
    return "Opening that for you."


def web_search(query: str) -> str:
    webbrowser.open("https://www.google.com/search?q=" + quote_plus(query))
    return f"Searching for {query}."


def youtube_play(query: str) -> str:
    webbrowser.open("https://www.youtube.com/results?search_query=" + quote_plus(query))
    return f"Playing {query} on YouTube."


def volume(direction: str) -> str:
    try:
        import pyautogui
        key = {"up": "volumeup", "down": "volumedown", "mute": "volumemute"}[direction]
        for _ in range(5 if direction != "mute" else 1):
            pyautogui.press(key)
        return "Done."
    except Exception:
        return "Volume control needs pyautogui installed."


def screenshot() -> str:
    try:
        import pyautogui
        path = Path.home() / "Pictures" / f"jarvis-{datetime.now():%Y%m%d-%H%M%S}.png"
        path.parent.mkdir(exist_ok=True)
        pyautogui.screenshot(str(path))
        return "Screenshot saved to Pictures."
    except Exception:
        return "Screenshot failed."


def type_text(text: str) -> str:
    try:
        import pyautogui
        pyautogui.write(text, interval=0.02)
        return "Typed."
    except Exception:
        return "Typing failed - is the target window focused?"


VALID_KEYS = {"enter", "tab", "esc", "escape", "space", "backspace", "delete",
              "up", "down", "left", "right", "home", "end", "pageup", "pagedown"}


def press_key(key: str) -> str:
    key = {"escape": "esc"}.get(key, key)
    if key not in VALID_KEYS and len(key) != 1:
        return f"I don't know the {key} key."
    try:
        import pyautogui
        pyautogui.press(key)
        return "Done."
    except Exception:
        return "Key press failed."


def lock() -> str:
    subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"])
    return "Locking."


def shutdown() -> str:
    subprocess.run(["shutdown", "/s", "/t", "30"])
    return "Shutting down in 30 seconds. Run shutdown /a to cancel."


def battery() -> str:
    try:
        import psutil
        b = psutil.sensors_battery()
        if b is None:
            return "No battery detected."
        return f"Battery is at {int(b.percent)} percent{', charging' if b.power_plugged else ''}."
    except Exception:
        return "Battery info unavailable."


def system_info() -> str:
    try:
        import psutil
        return (f"CPU at {psutil.cpu_percent()} percent, "
                f"RAM at {psutil.virtual_memory().percent} percent.")
    except Exception:
        return "System info unavailable."


def current_time() -> str:
    return "It's " + datetime.now().strftime("%I:%M %p") + "."


DISPATCH = {
    "open_app": lambda a: open_app(a), "close_app": lambda a: close_app(a),
    "open_url": lambda a: open_url(a), "web_search": lambda a: web_search(a),
    "youtube_play": lambda a: youtube_play(a), "volume": lambda a: volume(a),
    "screenshot": lambda a: screenshot(), "type_text": lambda a: type_text(a),
    "press_key": lambda a: press_key(a), "lock": lambda a: lock(),
    "shutdown": lambda a: shutdown(), "battery": lambda a: battery(),
    "system_info": lambda a: system_info(), "time": lambda a: current_time(),
}
