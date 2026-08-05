from dotenv import load_dotenv
import json
import os
import time
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
load_dotenv()

from tts_engine import ElevenLabsTTS

SAMPLES = {
    "Roger": "CwhRBWXzGAHq8TQ4Fs17",
    "Eric": "cjVigY5qzO86Huf0OWal",
    "Chris": "iP95p4xoKVk53GoZ742B",
    "Will": "bIHbv24MWmeRgasZH58o",
    "Brian": "nPczCjzI2devNBz1zQrb",
    "River": "SAz9YHcvj6GT2YYXdXww",
}

config = json.loads(Path("config.json").read_text(encoding="utf-8-sig"))
config["tts_provider"] = "elevenlabs"
config["elevenlabs_playback_mode"] = "pygame"
config["elevenlabs_model_id"] = "eleven_multilingual_v2"

def log(message):
    print(message)

for name, voice_id in SAMPLES.items():
    print(f"Testing {name}: {voice_id}")
    config["elevenlabs_voice_id"] = voice_id
    tts = ElevenLabsTTS(config, log)
    tts.speak(f"Salom Yaxyobek. Bu {name} ovozi. Jarvis uchun shu ovoz yoqadimi?")
    time.sleep(0.4)
