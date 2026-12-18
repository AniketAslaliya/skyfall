"""Local voice reply. pyttsx3 uses built-in Windows voices - zero setup.
The engine is created fresh for each reply: reusing one engine across
runAndWait() calls is a well-known pyttsx3 hang on Windows."""


from .status import status


class Speaker:
    def __init__(self, rate: int = 175):
        self.rate = rate

    def say(self, text: str) -> None:
        print("JARVIS:", text)
        try:
            import pyttsx3
            engine = pyttsx3.init()
            engine.setProperty("rate", self.rate)
            engine.say(text)
            with status("Speaking"):
                engine.runAndWait()
            engine.stop()
        except Exception:
            pass  # text reply already printed; never crash the loop for TTS
