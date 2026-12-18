import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).parent.parent))
from jarvis.brain import ask


class Resp:
    def __init__(self, status, body=None):
        self.status_code, self.body = status, body

    def json(self):
        return self.body

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))


def test_answer_and_request_shape():
    seen = {}

    def post(url, json, timeout):
        seen.update(url=url, **json)
        return Resp(200, {"message": {"content": "  Hi there. "}})

    assert ask("hello", "qwen2.5:3b", "http://x/", keep_alive="30m", post=post) == "Hi there."
    assert seen["url"] == "http://x/api/chat"
    assert seen["keep_alive"] == "30m" and seen["options"]["num_predict"] > 0
    assert seen["options"]["num_ctx"] == 2048
    assert seen["messages"][-1] == {"role": "user", "content": "hello"}


def test_ollama_not_running():
    def post(*a, **k):
        raise requests.ConnectionError()
    assert "isn't running" in ask("hi", "m", "http://x", post=post)


def test_model_missing():
    assert "ollama pull m" in ask("hi", "m", "http://x", post=lambda *a, **k: Resp(404))
