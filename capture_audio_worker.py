import json
import sys
import wave
from pathlib import Path

import speech_recognition as sr


def parse_device_index(value):
    if value in (None, "", "None", "null"):
        return None
    return int(value)


def main():
    if len(sys.argv) != 7:
        print("usage: capture_audio_worker.py DEVICE AMBIENT TIMEOUT PHRASE OUTPUT_WAV OUTPUT_JSON")
        raise SystemExit(2)

    device_index = parse_device_index(sys.argv[1])
    ambient_noise_duration = float(sys.argv[2])
    timeout = int(sys.argv[3])
    phrase_time_limit = int(sys.argv[4])
    output_wav = Path(sys.argv[5])
    output_json = Path(sys.argv[6])

    recognizer = sr.Recognizer()
    recognizer.pause_threshold = 1.0
    recognizer.energy_threshold = 120
    recognizer.dynamic_energy_threshold = True

    result = {"ok": False, "type": "unknown", "error": ""}

    try:
        with sr.Microphone(device_index=device_index) as source:
            recognizer.adjust_for_ambient_noise(source, duration=ambient_noise_duration)
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)

        output_wav.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(output_wav), "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(audio.sample_width)
            wav_file.setframerate(audio.sample_rate)
            wav_file.writeframes(audio.get_raw_data())

        result = {
            "ok": True,
            "type": "ok",
            "sample_rate": audio.sample_rate,
            "sample_width": audio.sample_width,
            "energy_threshold": recognizer.energy_threshold,
        }
    except sr.WaitTimeoutError:
        result = {"ok": False, "type": "listen_timeout", "error": "no speech detected"}
    except Exception as error:
        result = {"ok": False, "type": "capture_error", "error": str(error)}

    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
