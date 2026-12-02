"""
FitVision AI - Voice Coach

Offline text-to-speech (pyttsx3) with cooldown logic so the coach speaks
short cues, not continuously every frame.
"""
import time
from app.config import VOICE_COOLDOWN_SECONDS

try:
    import pyttsx3
    _TTS_AVAILABLE = True
except Exception:
    _TTS_AVAILABLE = False


class VoiceCoach:
    def __init__(self, enabled=True, cooldown_seconds=VOICE_COOLDOWN_SECONDS):
        self.enabled = enabled and _TTS_AVAILABLE
        self.cooldown_seconds = cooldown_seconds
        self._last_spoken_time = 0.0
        self._last_message = None
        self._engine = None
        if self.enabled:
            try:
                self._engine = pyttsx3.init()
                self._engine.setProperty("rate", 165)
            except Exception:
                self.enabled = False

    def set_volume(self, volume: float):
        """volume: 0.0 - 1.0"""
        if self._engine:
            self._engine.setProperty("volume", max(0.0, min(1.0, volume)))

    def speak(self, message: str, force: bool = False):
        """
        Speak a message if enabled, cooldown has elapsed, and it's not an
        immediate repeat of the last message (avoids annoying repetition).
        """
        if not self.enabled or not message:
            return

        now = time.time()
        cooldown_ok = (now - self._last_spoken_time) >= self.cooldown_seconds
        is_repeat = message == self._last_message

        if force or (cooldown_ok and not is_repeat):
            try:
                self._engine.say(message)
                self._engine.runAndWait()
                self._last_spoken_time = now
                self._last_message = message
            except Exception:
                pass  # fail silently - voice is optional, never block the workout

    def close(self):
        if self._engine:
            try:
                self._engine.stop()
            except Exception:
                pass
