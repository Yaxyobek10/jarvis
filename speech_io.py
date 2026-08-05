from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Callable, Iterable

import speech_recognition as sr


BASE_DIR = Path(__file__).resolve().parent
CAPTURE_DIR = BASE_DIR / "data" / "captures"
LATEST_WAV = CAPTURE_DIR / "latest_capture.wav"


def recognize_with_timeout(
    recognizer: sr.Recognizer,
    audio: sr.AudioData,
    languages: Iterable[str],
    timeout_seconds: int,
    on_error: Callable[[str], None] | None = None,
):
    """Recognize speech via a worker script so Windows does not re-import jarvis.py."""
    CAPTURE_DIR.mkdir(parents=True, exist_ok=True)
    input_wav = LATEST_WAV

    if not input_wav.exists():
        input_wav = CAPTURE_DIR / "recognize_input.wav"
        _write_audio_to_wav(audio, input_wav)

    for language in list(languages):
        output_json = CAPTURE_DIR / f"recognition_{language}.json"
        try:
            output_json.unlink()
        except FileNotFoundError:
            pass

        command = [
            sys.executable,
            str(BASE_DIR / "recognize_audio_worker.py"),
            str(input_wav),
            language,
            str(output_json),
        ]

        try:
            subprocess.run(
                command,
                cwd=BASE_DIR,
                timeout=timeout_seconds,
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
            )
        except subprocess.TimeoutExpired:
            if on_error:
                on_error(f"recognition timeout for {language}; worker killed")
            continue

        if not output_json.exists():
            if on_error:
                on_error(f"recognition returned no result for {language}")
            continue

        try:
            result = json.loads(output_json.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            if on_error:
                on_error(f"recognition invalid json for {language}: {error}")
            continue

        if result.get("ok"):
            return result["command"], result["language"]

        result_type = result.get("type")
        if result_type == "unknown":
            continue

        if on_error:
            on_error(f"recognition {result_type} for {language}: {result.get('error', '')}")

        if result_type == "request_error":
            return "", language

    return "", ""


def capture_audio_with_timeout(
    device_index,
    ambient_noise_duration,
    timeout,
    phrase_time_limit,
    capture_timeout_seconds,
    on_error: Callable[[str], None] | None = None,
):
    """Capture microphone audio in a separate worker script so Windows cannot hang Jarvis."""
    CAPTURE_DIR.mkdir(parents=True, exist_ok=True)
    output_wav = LATEST_WAV
    output_json = CAPTURE_DIR / "latest_capture.json"

    for path in (output_wav, output_json):
        try:
            path.unlink()
        except FileNotFoundError:
            pass

    device_arg = "None" if device_index is None else str(device_index)
    command = [
        sys.executable,
        str(BASE_DIR / "capture_audio_worker.py"),
        device_arg,
        str(ambient_noise_duration),
        str(timeout),
        str(phrase_time_limit),
        str(output_wav),
        str(output_json),
    ]

    try:
        subprocess.run(
            command,
            cwd=BASE_DIR,
            timeout=capture_timeout_seconds,
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
    except subprocess.TimeoutExpired:
        if on_error:
            on_error("audio capture timeout; worker killed")
        return None, "capture_timeout"

    if not output_json.exists():
        if on_error:
            on_error("audio capture returned no result file")
        return None, "capture_no_result"

    try:
        result = json.loads(output_json.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        if on_error:
            on_error(f"audio capture invalid result json: {error}")
        return None, "capture_error"

    if not result.get("ok"):
        if on_error:
            on_error(f"audio capture {result.get('type')}: {result.get('error', '')}")
        return None, result.get("type", "capture_error")

    if not output_wav.exists():
        if on_error:
            on_error("audio capture wav file missing")
        return None, "capture_no_audio"

    with sr.AudioFile(str(output_wav)) as source:
        local_recognizer = sr.Recognizer()
        audio = local_recognizer.record(source)

    return audio, "ok"


def _write_audio_to_wav(audio, output_wav):
    import wave

    with wave.open(str(output_wav), "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(audio.sample_width)
        wav_file.setframerate(audio.sample_rate)
        wav_file.writeframes(audio.get_raw_data())
