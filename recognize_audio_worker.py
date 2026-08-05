import json
import sys
from pathlib import Path

import speech_recognition as sr


def main():
    if len(sys.argv) != 4:
        print("usage: recognize_audio_worker.py INPUT_WAV LANGUAGE OUTPUT_JSON")
        raise SystemExit(2)

    input_wav = Path(sys.argv[1])
    language = sys.argv[2]
    output_json = Path(sys.argv[3])
    recognizer = sr.Recognizer()

    result = {"ok": False, "type": "unknown", "language": language, "error": ""}

    try:
        with sr.AudioFile(str(input_wav)) as source:
            audio = recognizer.record(source)
        command = recognizer.recognize_google(audio, language=language).lower()
        result = {"ok": True, "command": command, "language": language}
    except sr.UnknownValueError:
        result = {"ok": False, "type": "unknown", "language": language, "error": ""}
    except sr.RequestError as error:
        result = {"ok": False, "type": "request_error", "language": language, "error": str(error)}
    except Exception as error:
        result = {"ok": False, "type": "error", "language": language, "error": str(error)}

    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
