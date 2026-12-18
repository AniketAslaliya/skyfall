"""Rule-based intent parser. Instant, offline, no LLM needed for device commands."""
import re
from dataclasses import dataclass


@dataclass
class Intent:
    action: str
    arg: str = ""
    risky: bool = False


APP_ALIASES = {
    "chrome": "chrome", "google chrome": "chrome", "browser": "chrome",
    "vs code": "code", "vscode": "code", "visual studio code": "code",
    "notepad": "notepad", "calculator": "calc", "calc": "calc",
    "file explorer": "explorer", "explorer": "explorer", "files": "explorer",
    "settings": "ms-settings:", "terminal": "wt", "cmd": "cmd",
    "powershell": "powershell", "spotify": "spotify", "whatsapp": "whatsapp",
    "telegram": "telegram", "discord": "discord", "word": "winword",
    "excel": "excel", "powerpoint": "powerpnt", "paint": "mspaint",
    "task manager": "taskmgr", "downloads": "downloads", "documents": "documents",
}

SITES = {
    "youtube": "https://youtube.com", "google": "https://google.com",
    "gmail": "https://mail.google.com", "github": "https://github.com",
    "linkedin": "https://linkedin.com", "instagram": "https://instagram.com",
    "chatgpt": "https://chatgpt.com", "twitter": "https://x.com", "x": "https://x.com",
}


_NO = re.compile(r"\b(no|nope|nah|nahi|nahin|mat|cancel|stop|don't|dont|ruko|rehne do)\b")
_YES = re.compile(r"\b(yes|yeah|yep|yup|sure|ok|okay|confirm|go ahead|do it|haan|haa|han|ha|"
                  r"ji|ji haan|kar do|kardo|karo|bilkul|theek hai|thik hai)\b")


def is_yes(answer: str) -> bool:
    """Spoken or typed confirmation. Any 'no' word wins, so 'no, don't' is never a yes."""
    a = " " + answer.lower().strip(" .!?") + " "
    if a.strip() in ("y",):
        return True
    return not _NO.search(a) and bool(_YES.search(a))


def describe(intent: Intent) -> str:
    """Human question for a risky action: 'Should I close chrome?'."""
    what = {"close_app": f"close {intent.arg}", "lock": "lock the PC",
            "shutdown": "shut down the PC"}.get(intent.action, f"{intent.action} {intent.arg}")
    return f"Should I {what.strip()}?"


def parse(text: str) -> Intent:
    # Preserve case for dictated typing ("type Hello, World!").
    m = re.search(r"\btype (.+)", text.strip(), re.IGNORECASE)
    if m and not re.search(r"\b(open|close|search|play)\b", text, re.IGNORECASE):
        return Intent("type_text", m.group(1).strip().strip(".!?"))
    t = " " + text.lower().strip().strip(".!?") + " "
    t = re.sub(r"^\s*(hey\s+)?jarvis[,\s]+", " ", t)
    t = re.sub(r"\s+(please|plz|thanks|thank you)\s*$", " ", t)

    if re.search(r"\b(what time|time is it|current time)\b", t):
        return Intent("time")
    if re.search(r"\b(battery|charge)\b", t):
        return Intent("battery")
    if re.search(r"\b(system info|cpu|ram|memory usage)\b", t):
        return Intent("system_info")
    if re.search(r"\bscreenshot\b", t):
        return Intent("screenshot")
    if re.search(r"\b(volume up|increase volume|louder)\b", t):
        return Intent("volume", "up")
    if re.search(r"\b(volume down|decrease volume|quieter)\b", t):
        return Intent("volume", "down")
    if re.search(r"\b(mute|unmute)\b", t):
        return Intent("volume", "mute")
    if re.search(r"\block (the )?(pc|computer|laptop|screen)\b", t):
        return Intent("lock", risky=True)
    if re.search(r"\b(shut ?down|power off)\b", t):
        return Intent("shutdown", risky=True)

    # Hinglish commands (Aniket's natural register).
    if re.search(r"\b(time kya hai|samay kya hai|kitne baje)\b", t):
        return Intent("time")
    if re.search(r"\bbattery (kitni|kitna|check)\b", t):
        return Intent("battery")
    if re.search(r"\b(volume badhao|awaz badhao|sound badhao)\b", t):
        return Intent("volume", "up")
    if re.search(r"\b(volume kam|awaz kam|sound kam)\b", t):
        return Intent("volume", "down")
    m = re.search(r"\b(.+?) (?:youtube (?:pe|par) )?(?:chalao|bajao)\b", t)
    if m and "youtube" in t:
        return Intent("youtube_play", m.group(1).strip())
    m = re.search(r"\bsearch karo (.+)", t)
    if m:
        return Intent("web_search", m.group(1).strip())
    m = re.search(r"\b(.+?) band karo\b", t) or re.search(r"\bband karo (.+)", t)
    if m:
        name = m.group(1).strip()
        return Intent("close_app", APP_ALIASES.get(name, name), risky=True)
    m = re.search(r"\b(.+?) kholo\b", t) or re.search(r"\bkholo (.+)", t)
    if m:
        name = m.group(1).strip()
        if name in SITES:
            return Intent("open_url", SITES[name])
        return Intent("open_app", APP_ALIASES.get(name, name))

    m = re.search(r"\bplay (.+?) on youtube\b", t)
    if m:
        return Intent("youtube_play", m.group(1).strip())
    m = re.search(r"\bsearch (?:for )?(.+)", t)
    if m:
        return Intent("web_search", m.group(1).strip())
    m = re.search(r"\btype (.+)", t)
    if m:
        return Intent("type_text", m.group(1).strip())
    m = re.search(r"\bpress (.+)", t)
    if m:
        return Intent("press_key", m.group(1).strip().replace(" ", ""))
    m = re.search(r"\bclose (.+)", t)
    if m:
        name = m.group(1).strip()
        return Intent("close_app", APP_ALIASES.get(name, name), risky=True)
    m = re.search(r"\bopen (.+)", t)
    if m:
        name = m.group(1).strip()
        if name in SITES:
            return Intent("open_url", SITES[name])
        if "." in name and " " not in name:
            return Intent("open_url", "https://" + name)
        return Intent("open_app", APP_ALIASES.get(name, name))

    return Intent("chat", text.strip())
