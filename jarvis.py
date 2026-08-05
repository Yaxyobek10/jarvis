import json
import logging
import os
import time
from pathlib import Path

from dotenv import load_dotenv

import pyttsx3
import speech_recognition as sr

from commands import (
    COMMAND_KEYWORDS,
    contains_any,
    extract_command_after_wake,
    handle_command,
    is_wake_word,
    normalize_command,
)
from memory_store import MemoryStore
from speech_io import capture_audio_with_timeout, recognize_with_timeout
from speech_optimizer import optimize_for_speech
from tts_engine import ElevenLabsTTS

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

load_dotenv()


BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"
MEMORY_PATH = BASE_DIR / "memory.json"
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "jarvis_memory.sqlite3"
LOG_DIR = BASE_DIR / "logs"
LOG_PATH = LOG_DIR / "jarvis.log"

DEFAULT_CONFIG = {
    "assistant_name": "Jarvis",
    "user_name": "Yaxyobek",
    "wake_words": [
        "jarvis",
        "javis",
        "jervis",
        "travis",
        "service",
        "java is",
        "devices",
        "jorvis",
        "charvis",
    ],
    "listen_languages": ["uz-UZ", "en-US", "ru-RU"],
    "openai_model": "gpt-4o-mini",
    "direct_commands_without_wake_word": True,
    "voice_rate": 170,
    "voice_volume": 1.0,
    "voice_name": "",
    "tts_provider": "elevenlabs",
    "allow_tts_fallback": False,
    "elevenlabs_voice_id": "cjVigY5qzO86Huf0OWal",
    "elevenlabs_model_id": "eleven_multilingual_v2",
    "elevenlabs_output_format": "mp3_44100_128",
    "speech_optimizer_enabled": True,
    "browser": "default",
    "music_site": "youtube",
    "max_conversation_messages": 12,
    "listen_timeout": 6,
    "phrase_time_limit": 7,
    "recognition_timeout": 8,
    "capture_timeout": 12,
    "ambient_noise_duration": 0.2,
    "text_fallback_enabled": True,
    "apps": {
        "telegram": "",
        "chrome": "",
        "vscode": "",
    },
}

DEFAULT_MEMORY = {
    "user_name": "Yaxyobek",
    "favorite_music": "uzbek music",
    "frequent_sites": {
        "youtube": "https://youtube.com",
        "google": "https://google.com",
    },
    "common_commands": [],
    "conversation_history": [],
}

MONTHS_UZ = {
    1: "yanvar",
    2: "fevral",
    3: "mart",
    4: "aprel",
    5: "may",
    6: "iyun",
    7: "iyul",
    8: "avgust",
    9: "sentyabr",
    10: "oktyabr",
    11: "noyabr",
    12: "dekabr",
}

WEEKDAYS_UZ = {
    0: "dushanba",
    1: "seshanba",
    2: "chorshanba",
    3: "payshanba",
    4: "juma",
    5: "shanba",
    6: "yakshanba",
}


def load_json(path, default_data):
    if not path.exists():
        save_json(path, default_data)
        return default_data.copy()

    try:
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, json.JSONDecodeError):
        return default_data.copy()

    merged = default_data.copy()
    merged.update(data)
    return merged


def save_json(path, data):
    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)
        file.write("\n")


config = load_json(CONFIG_PATH, DEFAULT_CONFIG)
memory_store = MemoryStore(DB_PATH)
memory_store.migrate_from_json(MEMORY_PATH, DEFAULT_MEMORY)
memory = memory_store.export_memory()

LOG_DIR.mkdir(exist_ok=True)
logging.basicConfig(
    filename=LOG_PATH,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    encoding="utf-8",
)

def log_event(message):
    logging.info(message)


ASSISTANT_NAME = config["assistant_name"]

pyttsx3_engine = None


def get_pyttsx3_engine():
    global pyttsx3_engine

    if pyttsx3_engine is not None:
        return pyttsx3_engine

    try:
        pyttsx3_engine = pyttsx3.init()
        pyttsx3_engine.setProperty("rate", int(config.get("voice_rate", 170)))
        pyttsx3_engine.setProperty("volume", float(config.get("voice_volume", 1.0)))
        configure_voice(pyttsx3_engine)
        return pyttsx3_engine
    except Exception as error:
        log_event(f"pyttsx3 init error: {error}")
        return None


def configure_voice(engine):
    preferred_voice = str(config.get("voice_name", "")).strip().lower()
    if not preferred_voice:
        return

    for voice in engine.getProperty("voices"):
        voice_name = voice.name.lower()
        voice_id = voice.id.lower()
        if preferred_voice in voice_name or preferred_voice in voice_id:
            engine.setProperty("voice", voice.id)
            log_event(f"voice selected: {voice.name}")
            return

    log_event(f"configured voice not found: {preferred_voice}")


elevenlabs_tts = ElevenLabsTTS(config, log_event)

recognizer = sr.Recognizer()
recognizer.pause_threshold = 1.0
recognizer.energy_threshold = 120
recognizer.dynamic_energy_threshold = True


def speak(text):
    print(f"{ASSISTANT_NAME}: {text}")
    log_event(f"assistant: {text}")
    speech_text = text
    if config.get("speech_optimizer_enabled", True):
        speech_text = optimize_for_speech(text)

    if elevenlabs_tts.is_enabled():
        if elevenlabs_tts.speak(speech_text):
            return
        if not config.get("allow_tts_fallback", False):
            print("ElevenLabs ovoz bermadi. Quota yoki API keyni tekshiring.")
            return

    fallback_engine = get_pyttsx3_engine()
    if fallback_engine is None:
        print("TTS ishlamadi: ElevenLabs ham, pyttsx3 ham ovoz chiqara olmadi.")
        return

    fallback_engine.say(speech_text)
    fallback_engine.runAndWait()


def listen(prompt=None, phrase_time_limit=None, timeout=None):
    if prompt:
        speak(prompt)

    input_mode = config.get("input_mode", "voice")
    if input_mode == "text":
        try:
            typed_command = input("Buyruqni yozing: ")
        except EOFError:
            log_event("text input unavailable")
            return ""
        log_event(f"text input: {typed_command}")
        return normalize_command(typed_command)

    phrase_time_limit = phrase_time_limit or int(config.get("phrase_time_limit", 7))
    timeout = timeout or int(config.get("listen_timeout", 6))
    device_index = config.get("microphone_device_index")

    print("Listening...")
    log_event(
        "listening started | "
        f"device_index={device_index} | timeout={timeout} | phrase_time_limit={phrase_time_limit}"
    )
    audio, capture_status = capture_audio_with_timeout(
        device_index=device_index,
        ambient_noise_duration=float(config.get("ambient_noise_duration", 0.2)),
        timeout=timeout,
        phrase_time_limit=phrase_time_limit,
        capture_timeout_seconds=int(config.get("capture_timeout", timeout + phrase_time_limit + 3)),
        on_error=log_event,
    )

    if audio is None:
        if capture_status == "listen_timeout":
            print("Hech narsa eshitilmadi.")
            return ""

        print("Mikrofon javob bermadi yoki xato berdi.")
        if config.get("text_fallback_enabled", True):
            try:
                typed_command = input("Buyruqni yozing yoki Enter bosing: ")
            except EOFError:
                log_event("text fallback unavailable after capture error")
                return ""
            return normalize_command(typed_command)
        return ""

    log_event("audio captured")
    print("Recognizing...")
    log_event("recognition started")
    command, language = recognize_with_timeout(
        recognizer,
        audio,
        config["listen_languages"],
        int(config.get("recognition_timeout", 8)),
        on_error=log_event,
    )
    log_event(f"recognition finished | language={language} | success={bool(command)}")

    if command:
        command = normalize_command(command)
        print(f"You ({language}): {command}")
        log_event(f"user ({language}): {command}")
        return command

    print("Tushunmadim.")
    log_event("speech was not recognized")
    if config.get("text_fallback_enabled", True):
        try:
            typed_command = input("Tushunmadim. Buyruqni yozing yoki Enter bosing: ")
        except EOFError:
            log_event("text fallback unavailable after recognition failure")
            return ""
        return normalize_command(typed_command)

    return ""


def get_openai_client():
    if OpenAI is None:
        return None

    if not os.getenv("OPENAI_API_KEY"):
        return None

    try:
        return OpenAI()
    except Exception as error:
        log_event(f"openai client error: {error}")
        return None


def ask_ai(command):
    client = get_openai_client()

    if client is None:
        speak("OpenAI API key ulanmagan. Lekin oddiy buyruqlarni bajara olaman.")
        return

    user_name = memory_store.get_setting("user_name", config.get("user_name", "foydalanuvchi"))
    favorite_music = memory_store.get_setting("favorite_music", "uzbek music")
    max_history = int(config.get("max_conversation_messages", 12))
    history = memory_store.get_conversation_history(max_history)

    try:
        messages = [
            {
                "role": "system",
                "content": (
                    "You are Jarvis, a warm Uzbek Latin voice assistant. "
                    "Speak naturally, like a helpful friend. "
                    "Keep answers short because they will be read aloud. "
                    f"The user's name is {user_name}. "
                    f"The user's favorite music is {favorite_music}. "
                    "If the user asks for computer actions, explain briefly if you cannot do it directly."
                ),
            }
        ]
        messages.extend(history[-max_history:])
        messages.append({"role": "user", "content": command})

        response = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", config["openai_model"]),
            messages=messages,
        )
        answer = response.choices[0].message.content.strip()
        memory_store.add_conversation_message("user", command)
        memory_store.add_conversation_message("assistant", answer)
        memory.update(memory_store.export_memory())
        speak(answer)
    except Exception as error:
        log_event(f"openai request error: {error}")
        error_text = str(error).lower()
        if "insufficient_quota" in error_text or "quota" in error_text:
            speak("OpenAI limiti tugagan. Billingni tekshiring yoki oddiy buyruqlardan foydalaning.")
        else:
            speak("Kechirasiz, hozir AI javobini ololmadim.")


def confirm_action(action_name):
    answer = listen(
        f"{action_name} uchun ishonchingiz komilmi? Ha yoki yoq deb ayting.",
        phrase_time_limit=4,
        timeout=6,
    )
    return contains_any(answer, ["yes", "ha", "xa", "ok", "okay", "tasdiqla", "mayli"])


def remember_command(command):
    memory_store.add_command(command)
    memory["common_commands"] = memory_store.get_common_commands(30)


def build_context():
    return {
        "base_dir": BASE_DIR,
        "config": config,
        "memory": memory,
        "memory_store": memory_store,
        "state": {"conversation_mode": False},
        "save_memory": lambda: memory.update(memory_store.export_memory()),
        "speak": speak,
        "listen": listen,
        "ask_ai": ask_ai,
        "confirm_action": confirm_action,
        "log_event": log_event,
        "remember_command": remember_command,
        "months_uz": MONTHS_UZ,
        "weekdays_uz": WEEKDAYS_UZ,
    }


def main():
    user_name = memory_store.get_setting("user_name", config.get("user_name", "foydalanuvchi"))
    speak(f"Assalomu alaykum, {user_name}. Men tayyorman.")

    context = build_context()

    while True:
        heard_text = listen()

        if not heard_text:
            continue

        wake_words = config["wake_words"]
        if context["state"].get("conversation_mode") and not is_wake_word(heard_text, wake_words):
            if not handle_command(heard_text, context, allow_ai=True):
                break
        elif is_wake_word(heard_text, wake_words):
            command = extract_command_after_wake(heard_text, wake_words)

            if not command:
                command = listen("Labbay?", phrase_time_limit=8, timeout=8)

            if not handle_command(command, context, allow_ai=True):
                break
        elif config.get("direct_commands_without_wake_word", True) and contains_any(heard_text, COMMAND_KEYWORDS):
            if not handle_command(heard_text, context, allow_ai=False):
                break

        time.sleep(0.2)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nDastur toxtatildi.")


















