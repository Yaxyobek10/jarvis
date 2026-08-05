from dotenv import load_dotenv
import os

load_dotenv()

try:
    from elevenlabs.client import ElevenLabs
except ImportError:
    print("elevenlabs package o'rnatilmagan. Avval: pip install -r requirements.txt")
    raise SystemExit(1)

api_key = os.getenv("ELEVENLABS_API_KEY")
if not api_key:
    print("ELEVENLABS_API_KEY .env ichida topilmadi.")
    raise SystemExit(1)

client = ElevenLabs(api_key=api_key)
voices = client.voices.get_all()

for index, voice in enumerate(voices.voices, start=1):
    labels = getattr(voice, "labels", None) or {}
    description = getattr(voice, "description", "") or ""
    category = getattr(voice, "category", "") or ""
    print(f"[{index}] {voice.name}")
    print(f"    voice_id: {voice.voice_id}")
    if category:
        print(f"    category: {category}")
    if labels:
        label_text = ", ".join(f"{key}={value}" for key, value in labels.items())
        print(f"    labels: {label_text}")
    if description:
        print(f"    description: {description[:120]}")
    print()
