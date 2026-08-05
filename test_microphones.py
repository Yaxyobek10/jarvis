import sys
import time

import speech_recognition as sr


def test_device(index):
    recognizer = sr.Recognizer()
    started = time.time()
    try:
        with sr.Microphone(device_index=index) as source:
            print(f"[{index}] opened in {time.time() - started:.2f}s")
            recognizer.adjust_for_ambient_noise(source, duration=0.2)
            print(f"[{index}] energy_threshold={recognizer.energy_threshold}")
            return True
    except Exception as error:
        print(f"[{index}] error: {error}")
        return False


if len(sys.argv) > 1:
    indexes = [int(arg) for arg in sys.argv[1:]]
else:
    indexes = [0, 1, 6, 7, 15, 17, 18, 19, 20, 25, 26]

for index in indexes:
    test_device(index)
