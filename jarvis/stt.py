"""Local speech-to-text with faster-whisper.
Records until ~1.2s of silence after speech starts (max 8s), so short
commands like "open Chrome" don't wait the full window."""
import numpy as np
import sounddevice as sd

SAMPLE_RATE = 16000
BLOCK = int(0.25 * SAMPLE_RATE)  # 250ms chunks


class Listener:
    def __init__(self, model_name: str = "base"):
        from faster_whisper import WhisperModel
        self.model = WhisperModel(model_name, device="auto", compute_type="int8")

    def listen(self, max_seconds: int = 8) -> str:
        print("Listening... speak now")
        chunks, heard_speech, silent_blocks = [], False, 0
        with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32") as stream:
            for _ in range(int(max_seconds * SAMPLE_RATE / BLOCK)):
                block, _ = stream.read(BLOCK)
                block = block.flatten()
                chunks.append(block)
                if np.max(np.abs(block)) > 0.01:
                    heard_speech, silent_blocks = True, 0
                elif heard_speech:
                    silent_blocks += 1
                    if silent_blocks >= 5:  # ~1.25s of silence -> done
                        break
        if not heard_speech:
            return ""
        audio = np.concatenate(chunks)
        segments, _ = self.model.transcribe(audio, language=None, vad_filter=True)
        return " ".join(s.text for s in segments).strip()
