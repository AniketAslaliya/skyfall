"""Hands-free activation: "Hey Jarvis" wake word (openWakeWord, offline, CPU)
plus a global talk hotkey. Audio is only scored for the wake word; nothing is
recorded or transcribed until it fires."""
import threading

import numpy as np

SAMPLE_RATE = 16000
CHUNK = 1280  # 80 ms, the frame size openWakeWord expects


class WakeWord:
    def __init__(self, model: str = "hey_jarvis", threshold: float = 0.5):
        from openwakeword.model import Model
        from openwakeword.utils import download_models
        download_models([model])  # no-op once the model files exist
        self.model = Model(wakeword_models=[model], inference_framework="onnx")
        self.threshold = threshold

    def score(self, chunk_int16) -> float:
        return max(self.model.predict(chunk_int16).values())

    def detect_in(self, audio_int16) -> float:
        """Best score over a whole clip (for tests/tuning)."""
        self.reset()
        best = 0.0
        for i in range(0, len(audio_int16) - CHUNK + 1, CHUNK):
            best = max(best, self.score(audio_int16[i:i + CHUNK]))
        self.reset()
        return best

    def reset(self) -> None:
        self.model.reset()


def wait_for_trigger(wake, talk: threading.Event, stop: threading.Event,
                     muted: threading.Event) -> str:
    """Block until the wake word is heard or the talk hotkey is pressed.
    Returns 'wake', 'hotkey' or 'stop'. Holds the mic only while waiting."""
    import sounddevice as sd
    wake.reset()
    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="int16",
                        blocksize=CHUNK) as stream:
        while True:
            if stop.is_set():
                return "stop"
            if talk.is_set():
                talk.clear()
                return "hotkey"
            chunk, _ = stream.read(CHUNK)
            if muted.is_set():
                continue  # mic stays open but nothing is scored
            if wake.score(chunk.flatten()) >= wake.threshold:
                return "wake"


def to_int16(audio_float) -> np.ndarray:
    return (np.clip(audio_float, -1, 1) * 32767).astype(np.int16)
