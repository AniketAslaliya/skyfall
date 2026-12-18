"""Local speech-to-text with faster-whisper.
Records until ~1.2s of silence after speech starts (max 8s), so short
commands like "open Chrome" don't wait the full window.

Uses the NVIDIA GPU when the CUDA wheels (nvidia-cublas-cu12,
nvidia-cudnn-cu12) are installed, else falls back to CPU instead of crashing."""
import os
import sys
from pathlib import Path

import numpy as np
import sounddevice as sd

from .status import status

SAMPLE_RATE = 16000
BLOCK = int(0.25 * SAMPLE_RATE)  # 250ms chunks


def noise_peak(audio) -> float:
    """Typical loudest 250ms block of background noise (90th percentile, so one
    click doesn't count)."""
    n = len(audio) // BLOCK
    if n == 0:
        return 0.0
    peaks = np.abs(audio[: n * BLOCK]).reshape(n, BLOCK).max(axis=1)
    return float(np.percentile(peaks, 90))


def threshold_for(noise: float) -> float:
    """Speech threshold: comfortably above room noise, never below 0.01, and capped
    at 0.08 so a noisy moment during calibration can't make normal speech too quiet."""
    return round(min(0.08, max(0.01, noise * 2.5)), 4)


def _add_cuda_dll_dirs() -> None:
    """pip's nvidia-* wheels put DLLs in site-packages/nvidia/*/bin, which Windows
    doesn't search. Register them before ctranslate2 loads cuBLAS/cuDNN."""
    if sys.platform != "win32":
        return
    for sp in map(Path, sys.path):
        root = sp / "nvidia"
        if root.is_dir():
            for bin_dir in root.glob("*/bin"):
                os.add_dll_directory(str(bin_dir))
                os.environ["PATH"] = str(bin_dir) + os.pathsep + os.environ["PATH"]


def load_model(model_name: str, device: str = "auto"):
    """Return (model, device_used). 'auto' tries CUDA with a real test run,
    because a missing cuBLAS DLL only fails at the first transcribe."""
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
    from faster_whisper import WhisperModel
    if device in ("auto", "cuda"):
        _add_cuda_dll_dirs()
        try:
            model = WhisperModel(model_name, device="cuda", compute_type="int8_float16")
            list(model.transcribe(np.zeros(SAMPLE_RATE, dtype="float32"))[0])
            return model, "cuda"
        except Exception as exc:
            if device == "cuda":
                raise
            print(f"(GPU speech recognition unavailable: {exc}; using CPU)")
    return WhisperModel(model_name, device="cpu", compute_type="int8"), "cpu"


class Listener:
    def __init__(self, model_name: str = "small", device: str = "auto",
                 language=None, silence_threshold: float = 0.01, silence_blocks: int = 5,
                 prompt: str = ""):
        self.model, self.device = load_model(model_name, device)
        self.language = language  # None = auto-detect; "en" = Hinglish in Roman letters
        self.prompt = prompt or None  # vocabulary hint: biases spellings like "Chrome kholo"
        self.silence_threshold = silence_threshold
        self.silence_blocks = silence_blocks
        print(f"Speech recognition: whisper {model_name} on {self.device}")

    def calibrate(self, seconds: float = 1.5) -> float:
        """Measure room noise and set the speech threshold just above it."""
        audio = sd.rec(int(seconds * SAMPLE_RATE), samplerate=SAMPLE_RATE, channels=1,
                       dtype="float32")
        sd.wait()
        noise = noise_peak(audio.flatten())
        self.silence_threshold = threshold_for(noise)
        return noise

    def record(self, max_seconds: int = 8):
        chunks, heard_speech, silent_blocks = [], False, 0
        with status("Listening - speak now"), \
                sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32") as stream:
            for _ in range(int(max_seconds * SAMPLE_RATE / BLOCK)):
                block, _ = stream.read(BLOCK)
                block = block.flatten()
                chunks.append(block)
                if np.max(np.abs(block)) > self.silence_threshold:
                    heard_speech, silent_blocks = True, 0
                elif heard_speech:
                    silent_blocks += 1
                    if silent_blocks >= self.silence_blocks:  # ~1.25s of silence -> done
                        break
        return np.concatenate(chunks) if heard_speech else None

    def transcribe(self, audio) -> str:
        with status("Recognising"):
            segments, _ = self.model.transcribe(audio, language=self.language, vad_filter=True,
                                                beam_size=5, initial_prompt=self.prompt)
            return " ".join(s.text for s in segments).strip()

    def listen(self, max_seconds: int = 8) -> str:
        audio = self.record(max_seconds)
        return "" if audio is None else self.transcribe(audio)
