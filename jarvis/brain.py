"""Optional local LLM via Ollama. Device commands never need this."""
import requests

SYSTEM = ("You are JARVIS, a concise, helpful local voice assistant. "
          "Answer in 1-3 short sentences suitable for speaking aloud.")


def ask(prompt: str, model: str, url: str) -> str:
    try:
        r = requests.post(
            url.rstrip("/") + "/api/chat",
            json={"model": model, "stream": False, "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": prompt}]},
            timeout=120)
        r.raise_for_status()
        return r.json()["message"]["content"].strip()
    except Exception:
        return ("My local brain isn't running. Start Ollama and pull the model "
                "in config.json, or give me a device command like 'open Chrome'.")
