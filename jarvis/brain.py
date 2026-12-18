"""Optional local LLM via Ollama. Device commands never need this."""
import threading

import requests

SYSTEM = (
    "You are JARVIS, a concise, helpful local voice assistant. "
    "Answer in 1-3 short sentences suitable for speaking aloud, no markdown or lists. "
    "Reply in the user's language and style: English gets English; Hindi or "
    "Hinglish (Hindi written in English letters) gets Hinglish in English letters.")


def _options(max_tokens: int, num_ctx: int) -> dict:
    # 2048 ctx keeps llama3.2:3b 100% on a 4 GB GPU (~2x faster than 4096).
    return {"num_predict": max_tokens, "num_ctx": num_ctx, "temperature": 0.4}


def ask(prompt: str, model: str, url: str, keep_alive: str = "30m",
        max_tokens: int = 150, num_ctx: int = 2048, post=requests.post) -> str:
    base = url.rstrip("/")
    try:
        r = post(base + "/api/chat", timeout=120, json={
            "model": model, "stream": False, "keep_alive": keep_alive,
            "options": _options(max_tokens, num_ctx),
            "messages": [{"role": "system", "content": SYSTEM},
                         {"role": "user", "content": prompt}]})
    except requests.RequestException:
        return ("My local brain isn't running. Start Ollama, or give me a device "
                "command like 'open Chrome'.")
    if r.status_code == 404:
        return f"The model {model} isn't installed. Run: ollama pull {model}."
    try:
        r.raise_for_status()
        return r.json()["message"]["content"].strip()
    except Exception:
        return "My local brain gave an error. Try again?"


def warm_up(model: str, url: str, keep_alive: str = "30m",
            num_ctx: int = 2048) -> threading.Thread:
    """Load the model in the background so the first question doesn't wait ~5s."""
    def run():
        try:
            requests.post(url.rstrip("/") + "/api/generate", timeout=300,
                          json={"model": model, "keep_alive": keep_alive,
                                "options": {"num_ctx": num_ctx}})
        except requests.RequestException:
            pass  # Ollama is optional
    t = threading.Thread(target=run, daemon=True)
    t.start()
    return t
