import hashlib
import os
import time
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")


class ElevenLabsTTS:
    def __init__(self, config, log_event):
        self.config = config
        self.log_event = log_event
        self.client = None
        self.pygame_initialized = False

    def is_enabled(self):
        return self.config.get("tts_provider", "pyttsx3") == "elevenlabs"

    def speak(self, text):
        api_key = os.getenv("ELEVENLABS_API_KEY")
        if not api_key:
            self.log_event("ElevenLabs API key is not set")
            return False

        voice_id = self.config.get("elevenlabs_voice_id", "JBFqnCBsd6RMkjVDRZzb")
        model_id = self.config.get("elevenlabs_model_id", "eleven_multilingual_v2")
        output_path = self._cache_path(text, voice_id, model_id)

        if output_path.exists():
            self.log_event(f"ElevenLabs cache hit: {output_path}")
            return self._play_audio_file(output_path)

        try:
            from elevenlabs.client import ElevenLabs
        except ImportError:
            self.log_event("elevenlabs package is not installed")
            return False

        try:
            if self.client is None:
                self.client = ElevenLabs(api_key=api_key)

            audio = self.client.text_to_speech.convert(
                text=text,
                voice_id=voice_id,
                model_id=model_id,
                output_format=self.config.get("elevenlabs_output_format", "mp3_44100_128"),
            )
            audio_bytes = self._audio_to_bytes(audio)
            output_path.write_bytes(audio_bytes)
            self.log_event(f"ElevenLabs audio saved: {output_path}")
            return self._play_audio_file(output_path)
        except Exception as error:
            self.log_event(f"ElevenLabs TTS error: {error}")
            return False

    def _cache_path(self, text, voice_id, model_id):
        output_dir = Path(self.config.get("tts_cache_dir", "data/tts_cache"))
        output_dir.mkdir(parents=True, exist_ok=True)
        cache_key = f"{voice_id}|{model_id}|{text}".encode("utf-8")
        digest = hashlib.sha1(cache_key).hexdigest()[:16]
        return output_dir / f"jarvis_tts_{digest}.mp3"

    def _audio_to_bytes(self, audio):
        if isinstance(audio, bytes):
            return audio

        return b"".join(audio)

    def _play_audio_file(self, output_path):
        playback_mode = self.config.get("elevenlabs_playback_mode", "pygame")
        if playback_mode == "file":
            if os.name == "nt":
                os.startfile(output_path)
                return True
            return False

        return self._play_with_pygame(output_path)

    def _play_with_pygame(self, output_path):
        try:
            import pygame
        except ImportError:
            self.log_event("pygame is not installed; falling back to file playback")
            if os.name == "nt":
                os.startfile(output_path)
                return True
            return False

        try:
            if not self.pygame_initialized:
                pygame.mixer.init()
                self.pygame_initialized = True

            pygame.mixer.music.load(str(output_path))
            pygame.mixer.music.play()

            while pygame.mixer.music.get_busy():
                pygame.time.Clock().tick(20)

            return True
        except Exception as error:
            self.log_event(f"pygame playback error: {error}")
            if os.name == "nt":
                os.startfile(output_path)
                return True
            return False
