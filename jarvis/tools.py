"""Windows actions. Allowlist only - no arbitrary shell from voice."""
import json
import os
import re
import shutil
import subprocess
import time
import webbrowser
from datetime import datetime
from pathlib import Path
from urllib.parse import quote_plus


FOLDERS = {"downloads": Path.home() / "Downloads", "documents": Path.home() / "Documents",
           "desktop": Path.home() / "Desktop", "pictures": Path.home() / "Pictures"}
_CACHE = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "jarvis-local" / "startapps.json"
_CACHE_MAX_AGE = 24 * 3600


def _in_app_paths(name: str) -> bool:
    """True if the app is registered under Windows 'App Paths' (how `start` finds chrome)."""
    try:
        import winreg
    except ImportError:
        return False
    key = rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{name}.exe"
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            winreg.CloseKey(winreg.OpenKey(hive, key))
            return True
        except OSError:
            pass
    return False


def _start_apps(refresh: bool = False) -> dict:
    """Start-menu apps {lowercase name: AppID}, including Store apps. Cached for a day."""
    try:
        if not refresh and time.time() - _CACHE.stat().st_mtime < _CACHE_MAX_AGE:
            return json.loads(_CACHE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
             "Get-StartApps | Select-Object Name,AppID | ConvertTo-Json -Compress"],
            capture_output=True, text=True, encoding="utf-8", timeout=20,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        rows = json.loads(r.stdout or "[]")
        rows = [rows] if isinstance(rows, dict) else rows
        apps = {row["Name"].lower(): row["AppID"] for row in rows if row.get("Name")}
        _CACHE.parent.mkdir(parents=True, exist_ok=True)
        _CACHE.write_text(json.dumps(apps), encoding="utf-8")
        return apps
    except Exception:
        return {}


def match_start_app(name: str, apps: dict):
    """Best Start-menu entry for a spoken name: exact, then shortest whole-word
    match ("teams" -> "Microsoft Teams", not "Teams Machine-Wide Installer"),
    then shortest plain prefix."""
    name = name.lower().strip()
    if not name:
        return None
    if name in apps:
        return apps[name]
    for test in (lambda n: re.search(rf"\b{re.escape(name)}\b", n),
                 lambda n: n.startswith(name)):
        hits = sorted((n for n in apps if test(n)), key=len)
        if hits:
            return apps[hits[0]]
    return None


def resolve_app(name: str, which=shutil.which, app_paths=_in_app_paths, start_apps=_start_apps):
    """Return (kind, target) for an app name, or None if nothing matches.
    kind: 'folder' | 'uri' | 'exe' | 'appid'."""
    if name in FOLDERS:
        return "folder", str(FOLDERS[name])
    if name.endswith(":"):
        return "uri", name
    if " " not in name and (which(name) or app_paths(name)):
        return "exe", name
    appid = match_start_app(name, start_apps())
    if appid is None:  # maybe installed since the cache was written
        appid = match_start_app(name, start_apps(refresh=True))
    return ("appid", appid) if appid else None


def open_app(name: str) -> str:
    target = resolve_app(name)
    if target is None:
        return f"I couldn't find an app called {name}."
    kind, value = target
    try:
        if kind in ("folder", "uri"):
            os.startfile(value)  # noqa: S606 - Windows only
        elif kind == "exe":
            # 'start' resolves PATH and App Paths entries (chrome, winword, ...)
            subprocess.Popen(["cmd", "/c", "start", "", value], shell=False,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        else:
            subprocess.Popen(["explorer.exe", "shell:AppsFolder\\" + value])
        return f"Opening {name}."
    except Exception:
        return f"I couldn't open {name}."


def matching_exes(name: str, running) -> set:
    """Running exe names for an app: 'chrome' -> chrome.exe, 'whatsapp' -> WhatsApp.Root.exe."""
    stem = name.lower().removesuffix(".exe")
    out = set()
    for exe in running:
        s = exe.lower().removesuffix(".exe")
        if s == stem or s.startswith(stem + "."):
            out.add(exe)
    return out


def close_app(name: str) -> str:
    try:
        import psutil
        running = {p.info["name"] for p in psutil.process_iter(["name"]) if p.info["name"]}
    except Exception:
        running = {name if name.endswith(".exe") else name + ".exe"}
    exes = matching_exes(name, running)
    if not exes:
        return f"{name} doesn't seem to be running."
    ok = False
    for exe in exes:  # graceful close (no /F) so apps can save state
        r = subprocess.run(["taskkill", "/IM", exe], capture_output=True, text=True)
        ok = ok or r.returncode == 0
    return f"Closed {name}." if ok else f"I couldn't close {name}."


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
