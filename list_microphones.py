import speech_recognition as sr


try:
    names = sr.Microphone.list_microphone_names()
except Exception as error:
    print(f"Mikrofon ro'yxatini olishda xato: {error}")
    raise SystemExit(1)

if not names:
    print("Mikrofon topilmadi.")
    raise SystemExit(0)

for index, name in enumerate(names):
    print(f"[{index}] {name}")
