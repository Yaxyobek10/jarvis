import pyttsx3


engine = pyttsx3.init()
voices = engine.getProperty("voices")

for index, voice in enumerate(voices):
    print(f"[{index}] {voice.name}")
    print(f"    id: {voice.id}")
    print(f"    languages: {getattr(voice, 'languages', [])}")
