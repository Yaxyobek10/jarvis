import datetime
import os
import subprocess
import sys
import time
import webbrowser
from urllib.parse import quote_plus

import pyttsx3
import speech_recognition as sr

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None


# ---------- SETTINGS ----------
ASSISTANT_NAME = "Jarvis"
USER_NAME = "Yaxyobek"

WAKE_WORDS = [
    "jarvis",
    "jervis",
    "travis",
    "service",
    "java is",
    "devices",
]

LISTEN_LANGUAGES = ["en-US", "uz-UZ"]
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")


# ---------- VOICE ENGINE ----------
engine = pyttsx3.init()
engine.setProperty("rate", 170)
engine.setProperty("volume", 1.0)


def speak(text):
    print(f"{ASSISTANT_NAME}: {text}")
    engine.say(text)
    engine.runAndWait()


# ---------- RECOGNIZER ----------
recognizer = sr.Recognizer()
recognizer.pause_threshold = 0.8
recognizer.energy_threshold = 120
recognizer.dynamic_energy_threshold = True


def listen(prompt=None, phrase_time_limit=6, timeout=5):
    if prompt:
        speak(prompt)

    with sr.Microphone() as source:
        print("Listening...")
        recognizer.adjust_for_ambient_noise(source, duration=0.3)

        try:
            audio = recognizer.listen(
                source,
                timeout=timeout,
                phrase_time_limit=phrase_time_limit,
            )
        except sr.WaitTimeoutError:
            return ""

    for language in LISTEN_LANGUAGES:
        try:
            command = recognizer.recognize_google(audio, language=language).lower()
            print(f"You ({language}): {command}")
            return command
        except sr.UnknownValueError:
            continue
        except sr.RequestError:
            speak("Internet connection problem")
            return ""

    return ""


# ---------- HELPERS ----------
def contains_any(command, keywords):
    return any(keyword in command for keyword in keywords)


def extract_command_after_wake(text):
    for wake_word in WAKE_WORDS:
        if wake_word in text:
            return text.replace(wake_word, "", 1).strip(" ,.!?")
    return ""


def is_wake_word(text):
    return contains_any(text, WAKE_WORDS)


def confirm_action(action_name):
    answer = listen(
        f"Are you sure you want to {action_name}? Say yes or no.",
        phrase_time_limit=4,
        timeout=6,
    )
    return contains_any(answer, ["yes", "ha", "xa", "ok", "okay", "tasdiqla"])


def get_openai_client():
    if OpenAI is None:
        return None

    if not os.getenv("OPENAI_API_KEY"):
        return None

    try:
        return OpenAI()
    except Exception as error:
        print("OpenAI client error:", error)
        return None


# ---------- COMMANDS ----------
def greet():
    speak(f"Hello {USER_NAME}")


def tell_time():
    now = datetime.datetime.now().strftime("%H:%M")
    speak(f"The time is {now}")


def tell_date():
    today = datetime.datetime.now().strftime("%A, %B %d, %Y")
    speak(f"Today is {today}")


def open_youtube():
    speak("Opening YouTube")
    webbrowser.open("https://youtube.com")


def open_google():
    speak("Opening Google")
    webbrowser.open("https://google.com")


def search_google(command):
    query = command

    for word in ["search", "google search", "qidir", "qidiring", "izla"]:
        query = query.replace(word, "")

    query = query.strip(" ,.!?")

    if not query:
        query = listen("What should I search?", phrase_time_limit=7, timeout=8)

    if query:
        webbrowser.open(f"https://www.google.com/search?q={quote_plus(query)}")
        speak("Here is what I found")
    else:
        speak("I did not hear the search text")


def shutdown_computer():
    if confirm_action("shut down the computer"):
        speak("Shutting down in 10 seconds")
        subprocess.run(["shutdown", "/s", "/t", "10"], check=False)
    else:
        speak("Cancelled")


def restart_computer():
    if confirm_action("restart the computer"):
        speak("Restarting in 5 seconds")
        subprocess.run(["shutdown", "/r", "/t", "5"], check=False)
    else:
        speak("Cancelled")


def ask_ai(command):
    client = get_openai_client()

    if client is None:
        speak("My AI brain is not connected. Please set OPENAI_API_KEY.")
        return

    try:
        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are Jarvis, a helpful voice assistant. "
                        "Answer shortly, clearly, and naturally."
                    ),
                },
                {"role": "user", "content": command},
            ],
        )
        answer = response.choices[0].message.content.strip()
        speak(answer)
    except Exception as error:
        print("OpenAI request error:", error)
        speak("Sorry, I could not get an AI answer right now.")


def handle_command(command):
    if not command:
        return True

    if contains_any(command, ["exit", "quit", "stop", "goodbye", "toxta", "to'xta"]):
        speak("Goodbye")
        return False

    if contains_any(command, ["hello", "hi", "salom"]):
        greet()
    elif contains_any(command, ["time", "soat", "vaqt"]):
        tell_time()
    elif contains_any(command, ["date", "sana", "kun"]):
        tell_date()
    elif contains_any(command, ["youtube", "yutub"]):
        open_youtube()
    elif contains_any(command, ["google open", "open google", "google och"]):
        open_google()
    elif contains_any(command, ["search", "google search", "qidir", "qidiring", "izla"]):
        search_google(command)
    elif contains_any(command, ["shutdown", "turn off", "ochir", "o'chir"]):
        shutdown_computer()
    elif contains_any(command, ["restart", "qayta ishga tushir"]):
        restart_computer()
    else:
        ask_ai(command)

    return True


def main():
    greet()
    speak("I am ready. Say Jarvis, then your command.")

    while True:
        heard_text = listen(phrase_time_limit=7, timeout=8)

        if not heard_text:
            continue

        if is_wake_word(heard_text):
            command = extract_command_after_wake(heard_text)

            if not command:
                command = listen("Yes?", phrase_time_limit=8, timeout=8)

            if not handle_command(command):
                break

        time.sleep(0.2)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped by user")
