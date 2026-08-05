import ctypes
import datetime
import os
import subprocess
import webbrowser
from pathlib import Path
from urllib.parse import quote_plus


COMMAND_KEYWORDS = [
    "exit",
    "quit",
    "stop",
    "goodbye",
    "toxta",
    "to'xta",
    "bas",
    "tamom",
    "salom",
    "assalomu alaykum",
    "time",
    "soat",
    "vaqt",
    "nechi boldi",
    "soat nechi",
    "date",
    "sana",
    "kun",
    "bugun qanaqa kun",
    "bugun nima kun",
    "youtube",
    "yutub",
    "youtube da",
    "yutubdan",
    "youtube dan",
    "google och",
    "googleni och",
    "play music",
    "music",
    "musiqa",
    "qo'shiq",
    "qoshiq",
    "ashula",
    "song",
    "keyingi",
    "pauza",
    "davom ettir",
    "calculator",
    "calc",
    "kalkulyator",
    "hisoblagich",
    "notepad",
    "bloknot",
    "telegram",
    "chrome",
    "xrom",
    "vscode",
    "visual studio code",
    "vs code",
    "search",
    "google search",
    "qidir",
    "qidiring",
    "izla",
    "topib ber",
    "ovozni oshir",
    "ovozni kotar",
    "ovozni pasaytir",
    "ovozni kamaytir",
    "mute",
    "screenshot",
    "skrinshot",
    "ekranni rasmga ol",
    "lock",
    "qulfla",
    "wifi",
    "wi-fi",
    "bluetooth",
    "sleep",
    "uyqu",
    "shutdown",
    "turn off",
    "ochir",
    "o'chir",
    "restart",
    "qayta ishga tushir",
    "qayta yoq",
    "ismim",
    "meni ismim",
    "mening ismim",
    "sevimli musiqa",
    "suhbatlashamiz",
    "gaplashamiz",
    "suhbat rejimi",
    "suhbatni tugat",
    "gaplashishni tugat",
    "xotirani tozala",
]


def normalize_command(text):
    text = text.lower().strip()
    replacements = {
        "`": "'",
        "\u2019": "'",
        "\u2018": "'",
        "\u02bc": "'",
        "o'": "o",
        "g'": "g",
        "yo'": "yo",
        "qo'": "qo",
        "o`": "o",
        "g`": "g",
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    return " ".join(text.split())


def contains_any(command, keywords):
    normalized_command = normalize_command(command)
    command_words = normalized_command.split()

    for keyword in keywords:
        normalized_keyword = normalize_command(keyword)
        if len(normalized_keyword) <= 3 and " " not in normalized_keyword:
            if normalized_keyword in command_words:
                return True
        elif normalized_keyword in normalized_command:
            return True

    return False


def is_wake_word(text, wake_words):
    return contains_any(text, wake_words)


def extract_command_after_wake(text, wake_words):
    text = normalize_command(text)
    for wake_word in wake_words:
        wake_word = normalize_command(wake_word)
        if wake_word in text:
            return text.replace(wake_word, "", 1).strip(" ,.!?")
    return ""


def speak(context, text):
    context["speak"](text)


def log(context, text):
    context["log_event"](text)


def strip_words(command, words):
    query = normalize_command(command)
    for word in words:
        query = query.replace(normalize_command(word), "")
    return query.strip(" ,.!?")


def open_url(context, url, message):
    speak(context, message)
    webbrowser.open(url)


def press_key(vk_code):
    ctypes.windll.user32.keybd_event(vk_code, 0, 0, 0)
    ctypes.windll.user32.keybd_event(vk_code, 0, 2, 0)


def open_app(context, app_name, fallback_commands):
    apps = context["config"].get("apps", {})
    configured_path = apps.get(app_name, "")

    try:
        if configured_path and Path(configured_path).exists():
            subprocess.Popen([configured_path])
        else:
            for command in fallback_commands:
                try:
                    subprocess.Popen(command)
                    break
                except OSError:
                    continue
            else:
                raise OSError(f"{app_name} topilmadi")

        speak(context, f"{app_name} ochilyapti.")
    except OSError as error:
        log(context, f"open app error ({app_name}): {error}")
        speak(context, f"{app_name} ochilmadi. config.json ichida path yozib qoying.")


def greet(context):
    user_name = context["memory"].get("user_name") or context["config"].get("user_name", "foydalanuvchi")
    speak(context, f"Assalomu alaykum, {user_name}.")


def tell_time(context):
    now = datetime.datetime.now().strftime("%H:%M")
    speak(context, f"Hozir soat {now}.")


def tell_date(context):
    today = datetime.datetime.now()
    weekday = context["weekdays_uz"][today.weekday()]
    month = context["months_uz"][today.month]
    speak(context, f"Bugun {today.day}-{month}, {today.year}-yil, {weekday}.")


def search_google(command, context):
    query = strip_words(command, ["search", "google search", "qidir", "qidiring", "izla", "google", "topib ber"])

    if not query:
        query = context["listen"]("Nimani qidiray?", phrase_time_limit=7, timeout=8)

    if query:
        open_url(context, f"https://www.google.com/search?q={quote_plus(query)}", "Mana, qidiruv natijalari.")
    else:
        speak(context, "Qidiriladigan matnni eshitmadim.")


def search_youtube(command, context):
    query = strip_words(
        command,
        ["youtube da", "youtube dan", "yutubdan", "youtube", "yutub", "qidir", "qidiring", "izla", "top", "topib ber"],
    )

    if not query:
        query = context["listen"]("YouTube da nimani qidiray?", phrase_time_limit=7, timeout=8)

    if query:
        open_url(context, f"https://www.youtube.com/results?search_query={quote_plus(query)}", "YouTube qidiruv natijalari.")
    else:
        speak(context, "Qidiriladigan matnni eshitmadim.")


def play_music(command, context):
    memory = context["memory"]
    query = strip_words(
        command,
        ["play music", "music", "musiqa", "qo'shiq", "qoshiq", "ashula", "song", "play", "qoy", "yoq"],
    )

    if not query:
        query = memory.get("favorite_music") or "uzbek music"

    music_site = context["config"].get("music_site", "youtube")
    if music_site == "google":
        url = f"https://www.google.com/search?q={quote_plus(query + ' music')}"
    else:
        url = f"https://www.youtube.com/results?search_query={quote_plus(query)}"

    open_url(context, url, "Musiqa ochilyapti.")


def media_next(context):
    press_key(0xB0)
    speak(context, "Keyingi musiqa.")


def media_play_pause(context):
    press_key(0xB3)
    speak(context, "Musiqa pauza yoki davom ettirildi.")


def volume_up(context):
    for _ in range(5):
        press_key(0xAF)
    speak(context, "Ovoz oshirildi.")


def volume_down(context):
    for _ in range(5):
        press_key(0xAE)
    speak(context, "Ovoz pasaytirildi.")


def volume_mute(context):
    press_key(0xAD)
    speak(context, "Ovoz yoqildi yoki ochirildi.")


def take_screenshot(context):
    screenshots_dir = Path(context["base_dir"]) / "screenshots"
    screenshots_dir.mkdir(exist_ok=True)
    output = screenshots_dir / f"screenshot_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
    script = (
        "Add-Type -AssemblyName System.Windows.Forms; "
        "Add-Type -AssemblyName System.Drawing; "
        "$bounds=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds; "
        "$bmp=New-Object System.Drawing.Bitmap $bounds.Width,$bounds.Height; "
        "$graphics=[System.Drawing.Graphics]::FromImage($bmp); "
        "$graphics.CopyFromScreen($bounds.Location,[System.Drawing.Point]::Empty,$bounds.Size); "
        f"$bmp.Save('{output}',[System.Drawing.Imaging.ImageFormat]::Png); "
        "$graphics.Dispose(); $bmp.Dispose();"
    )

    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", script], check=True)
        speak(context, "Skrinshot olindi.")
        log(context, f"screenshot saved: {output}")
    except subprocess.CalledProcessError as error:
        log(context, f"screenshot error: {error}")
        speak(context, "Skrinshot olinmadi.")


def open_windows_setting(context, setting_uri, message):
    try:
        os.startfile(setting_uri)
        speak(context, message)
    except OSError as error:
        log(context, f"settings open error ({setting_uri}): {error}")
        speak(context, "Sozlama oynasi ochilmadi.")


def lock_screen(context):
    speak(context, "Ekran qulflanmoqda.")
    subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"], check=False)


def sleep_computer(context):
    if context["confirm_action"]("kompyuterni uyqu rejimiga otkazish"):
        speak(context, "Kompyuter uyqu rejimiga otkazilmoqda.")
        subprocess.run(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"], check=False)
    else:
        speak(context, "Bekor qilindi.")


def shutdown_computer(context):
    if context["confirm_action"]("kompyuterni ochirish"):
        speak(context, "Kompyuter 10 soniyadan keyin ochiriladi.")
        subprocess.run(["shutdown", "/s", "/t", "10"], check=False)
    else:
        speak(context, "Bekor qilindi.")


def restart_computer(context):
    if context["confirm_action"]("kompyuterni qayta ishga tushirish"):
        speak(context, "Kompyuter 5 soniyadan keyin qayta ishga tushadi.")
        subprocess.run(["shutdown", "/r", "/t", "5"], check=False)
    else:
        speak(context, "Bekor qilindi.")


def set_user_name(command, context):
    name = strip_words(command, ["ismim", "meni ismim", "mening ismim", "is my name", "my name is"])
    name = name.strip()

    if not name:
        name = context["listen"]("Ismingiz nima?", phrase_time_limit=5, timeout=6)

    if name:
        context["memory_store"].set_setting("user_name", name.title())
        context["save_memory"]()
        speak(context, f"Yaxshi, endi sizni {name.title()} deb eslab qolaman.")
    else:
        speak(context, "Ismni eshitmadim.")


def set_favorite_music(command, context):
    query = strip_words(command, ["sevimli musiqa", "yoqtirgan musiqa", "favorite music"])

    if not query:
        query = context["listen"]("Qanday musiqani yoqtirasiz?", phrase_time_limit=6, timeout=6)

    if query:
        context["memory_store"].set_setting("favorite_music", query)
        context["save_memory"]()
        speak(context, f"Yaxshi, sevimli musiqa sifatida {query} ni eslab qoldim.")
    else:
        speak(context, "Musiqa nomini eshitmadim.")


def start_conversation_mode(context):
    context["state"]["conversation_mode"] = True
    speak(context, "Mayli, suhbat rejimini yoqdim. Endi bemalol gaplashamiz.")


def stop_conversation_mode(context):
    context["state"]["conversation_mode"] = False
    speak(context, "Suhbat rejimini tugatdim. Endi oddiy buyruq rejimidaman.")


def clear_conversation_history(context):
    context["memory_store"].clear_conversation_history()
    context["save_memory"]()
    speak(context, "Suhbat xotirasi tozalandi.")


INTENT_RULES = [
    {"name": "STOP_CONVERSATION", "keywords": ["suhbatni tugat", "gaplashishni tugat"]},
    {"name": "START_CONVERSATION", "keywords": ["suhbatlashamiz", "gaplashamiz", "suhbat rejimi"]},
    {"name": "CLEAR_MEMORY", "keywords": ["xotirani tozala", "suhbat xotirasini tozala"]},
    {"name": "EXIT", "keywords": ["exit", "quit", "stop", "goodbye", "toxta", "to'xta", "bas", "tamom"]},
    {"name": "SET_USER_NAME", "keywords": ["ismim", "meni ismim", "mening ismim"]},
    {"name": "SET_FAVORITE_MUSIC", "keywords": ["sevimli musiqa", "yoqtirgan musiqa", "favorite music"]},
    {"name": "GREET", "keywords": ["hello", "hi", "salom", "assalomu alaykum"]},
    {"name": "TELL_TIME", "keywords": ["time", "soat", "vaqt", "nechi boldi", "soat nechi"]},
    {"name": "TELL_DATE", "keywords": ["date", "sana", "kun", "bugun qanaqa kun", "bugun nima kun"]},
    {"name": "SEARCH_YOUTUBE", "keywords": ["youtube da", "youtube dan", "yutubdan"]},
    {"name": "OPEN_YOUTUBE", "keywords": ["youtube", "yutub", "yu tub", "utub"]},
    {"name": "OPEN_GOOGLE", "keywords": ["google open", "open google", "google och", "googleni och"]},
    {"name": "OPEN_TELEGRAM", "keywords": ["telegram"]},
    {"name": "OPEN_CHROME", "keywords": ["chrome", "xrom"]},
    {"name": "OPEN_VSCODE", "keywords": ["vscode", "visual studio code", "vs code"]},
    {"name": "PLAY_MUSIC", "keywords": ["play music", "music", "musiqa", "qo'shiq", "qoshiq", "ashula", "song"]},
    {"name": "MEDIA_NEXT", "keywords": ["keyingi", "next"]},
    {"name": "MEDIA_PLAY_PAUSE", "keywords": ["pauza", "pause", "davom ettir", "resume"]},
    {"name": "OPEN_CALCULATOR", "keywords": ["calculator", "calc", "kalkulyator", "hisoblagich"]},
    {"name": "OPEN_NOTEPAD", "keywords": ["notepad", "bloknot"]},
    {"name": "SEARCH_GOOGLE", "keywords": ["search", "google search", "qidir", "qidiring", "izla", "topib ber"]},
    {"name": "VOLUME_UP", "keywords": ["ovozni oshir", "ovozni kotar", "volume up"]},
    {"name": "VOLUME_DOWN", "keywords": ["ovozni pasaytir", "ovozni kamaytir", "volume down"]},
    {"name": "VOLUME_MUTE", "keywords": ["mute", "ovozni ochir", "ovozni yoq"]},
    {"name": "TAKE_SCREENSHOT", "keywords": ["screenshot", "skrinshot", "ekranni rasmga ol"]},
    {"name": "LOCK_SCREEN", "keywords": ["lock", "qulfla", "ekranni qulfla"]},
    {"name": "OPEN_WIFI_SETTINGS", "keywords": ["wifi", "wi-fi"]},
    {"name": "OPEN_BLUETOOTH_SETTINGS", "keywords": ["bluetooth"]},
    {"name": "SLEEP_COMPUTER", "keywords": ["sleep", "uyqu"]},
    {"name": "SHUTDOWN_COMPUTER", "keywords": ["shutdown", "turn off", "ochir", "o'chir", "kompyuterni ochir"]},
    {"name": "RESTART_COMPUTER", "keywords": ["restart", "qayta ishga tushir", "qayta yoq"]},
]


def detect_intent(command):
    command = normalize_command(command)
    for rule in INTENT_RULES:
        if contains_any(command, rule["keywords"]):
            return {
                "name": rule["name"],
                "confidence": 1.0,
                "entities": {"raw_text": command},
            }

    return {"name": "AI_CHAT", "confidence": 0.0, "entities": {"raw_text": command}}


INTENT_TO_TOOL = {
    "STOP_CONVERSATION": "stop_conversation_mode",
    "START_CONVERSATION": "start_conversation_mode",
    "CLEAR_MEMORY": "clear_conversation_history",
    "SET_USER_NAME": "set_user_name",
    "SET_FAVORITE_MUSIC": "set_favorite_music",
    "GREET": "greet",
    "TELL_TIME": "tell_time",
    "TELL_DATE": "tell_date",
    "SEARCH_YOUTUBE": "search_youtube",
    "OPEN_YOUTUBE": "open_youtube",
    "OPEN_GOOGLE": "open_google",
    "OPEN_TELEGRAM": "open_telegram",
    "OPEN_CHROME": "open_chrome",
    "OPEN_VSCODE": "open_vscode",
    "PLAY_MUSIC": "play_music",
    "MEDIA_NEXT": "media_next",
    "MEDIA_PLAY_PAUSE": "media_play_pause",
    "OPEN_CALCULATOR": "open_calculator",
    "OPEN_NOTEPAD": "open_notepad",
    "SEARCH_GOOGLE": "search_google",
    "VOLUME_UP": "volume_up",
    "VOLUME_DOWN": "volume_down",
    "VOLUME_MUTE": "volume_mute",
    "TAKE_SCREENSHOT": "take_screenshot",
    "LOCK_SCREEN": "lock_screen",
    "OPEN_WIFI_SETTINGS": "open_wifi_settings",
    "OPEN_BLUETOOTH_SETTINGS": "open_bluetooth_settings",
    "SLEEP_COMPUTER": "sleep_computer",
    "SHUTDOWN_COMPUTER": "shutdown_computer",
    "RESTART_COMPUTER": "restart_computer",
}

TOOL_SCHEMAS = [
    {
        "name": "stop_conversation_mode",
        "description": "Suhbat rejimini o'chirib, oddiy buyruq rejimiga qaytaradi.",
        "intent": "STOP_CONVERSATION",
        "dangerous": False,
    },
    {
        "name": "start_conversation_mode",
        "description": "Jarvisni erkin suhbat rejimiga o'tkazadi.",
        "intent": "START_CONVERSATION",
        "dangerous": False,
    },
    {
        "name": "clear_conversation_history",
        "description": "AI suhbat tarixini memory.json ichidan tozalaydi.",
        "intent": "CLEAR_MEMORY",
        "dangerous": False,
    },
    {"name": "set_user_name", "description": "Foydalanuvchi ismini xotiraga yozadi.", "intent": "SET_USER_NAME", "dangerous": False},
    {"name": "set_favorite_music", "description": "Sevimli musiqa sozlamasini xotiraga yozadi.", "intent": "SET_FAVORITE_MUSIC", "dangerous": False},
    {"name": "greet", "description": "Foydalanuvchi bilan salomlashadi.", "intent": "GREET", "dangerous": False},
    {"name": "tell_time", "description": "Joriy vaqtni aytadi.", "intent": "TELL_TIME", "dangerous": False},
    {"name": "tell_date", "description": "Bugungi sanani o'zbekcha aytadi.", "intent": "TELL_DATE", "dangerous": False},
    {"name": "search_youtube", "description": "YouTube ichida berilgan so'rovni qidiradi.", "intent": "SEARCH_YOUTUBE", "dangerous": False},
    {"name": "open_youtube", "description": "YouTube saytini ochadi.", "intent": "OPEN_YOUTUBE", "dangerous": False},
    {"name": "open_google", "description": "Google saytini ochadi.", "intent": "OPEN_GOOGLE", "dangerous": False},
    {"name": "open_telegram", "description": "Telegram dasturini ochadi.", "intent": "OPEN_TELEGRAM", "dangerous": False},
    {"name": "open_chrome", "description": "Chrome brauzerini ochadi.", "intent": "OPEN_CHROME", "dangerous": False},
    {"name": "open_vscode", "description": "Visual Studio Code dasturini ochadi.", "intent": "OPEN_VSCODE", "dangerous": False},
    {"name": "play_music", "description": "YouTube yoki sozlangan music site orqali musiqa qidiradi.", "intent": "PLAY_MUSIC", "dangerous": False},
    {"name": "media_next", "description": "Media key orqali keyingi trekka o'tadi.", "intent": "MEDIA_NEXT", "dangerous": False},
    {"name": "media_play_pause", "description": "Media play/pause tugmasini bosadi.", "intent": "MEDIA_PLAY_PAUSE", "dangerous": False},
    {"name": "open_calculator", "description": "Windows kalkulyatorini ochadi.", "intent": "OPEN_CALCULATOR", "dangerous": False},
    {"name": "open_notepad", "description": "Windows bloknotini ochadi.", "intent": "OPEN_NOTEPAD", "dangerous": False},
    {"name": "search_google", "description": "Google orqali internet qidiruv qiladi.", "intent": "SEARCH_GOOGLE", "dangerous": False},
    {"name": "volume_up", "description": "Windows ovozini oshiradi.", "intent": "VOLUME_UP", "dangerous": False},
    {"name": "volume_down", "description": "Windows ovozini pasaytiradi.", "intent": "VOLUME_DOWN", "dangerous": False},
    {"name": "volume_mute", "description": "Windows ovozini mute/unmute qiladi.", "intent": "VOLUME_MUTE", "dangerous": False},
    {"name": "take_screenshot", "description": "Ekran rasmini screenshots papkasiga saqlaydi.", "intent": "TAKE_SCREENSHOT", "dangerous": False},
    {"name": "lock_screen", "description": "Windows ekranini qulflaydi.", "intent": "LOCK_SCREEN", "dangerous": False},
    {"name": "open_wifi_settings", "description": "Windows Wi-Fi sozlamalarini ochadi.", "intent": "OPEN_WIFI_SETTINGS", "dangerous": False},
    {"name": "open_bluetooth_settings", "description": "Windows Bluetooth sozlamalarini ochadi.", "intent": "OPEN_BLUETOOTH_SETTINGS", "dangerous": False},
    {"name": "sleep_computer", "description": "Kompyuterni uyqu rejimiga o'tkazadi, oldin tasdiq so'raydi.", "intent": "SLEEP_COMPUTER", "dangerous": True},
    {"name": "shutdown_computer", "description": "Kompyuterni o'chiradi, oldin tasdiq so'raydi.", "intent": "SHUTDOWN_COMPUTER", "dangerous": True},
    {"name": "restart_computer", "description": "Kompyuterni qayta ishga tushiradi, oldin tasdiq so'raydi.", "intent": "RESTART_COMPUTER", "dangerous": True},
]

TOOL_HANDLERS = {
    "stop_conversation_mode": lambda command, context: stop_conversation_mode(context),
    "start_conversation_mode": lambda command, context: start_conversation_mode(context),
    "clear_conversation_history": lambda command, context: clear_conversation_history(context),
    "set_user_name": set_user_name,
    "set_favorite_music": set_favorite_music,
    "greet": lambda command, context: greet(context),
    "tell_time": lambda command, context: tell_time(context),
    "tell_date": lambda command, context: tell_date(context),
    "search_youtube": search_youtube,
    "open_youtube": lambda command, context: open_url(context, "https://youtube.com", "YouTube ochilyapti."),
    "open_google": lambda command, context: open_url(context, "https://google.com", "Google ochilyapti."),
    "open_telegram": lambda command, context: open_app(context, "telegram", [["Telegram.exe"], ["cmd", "/c", "start", "", "telegram:"]]),
    "open_chrome": lambda command, context: open_app(context, "chrome", [["chrome.exe"], ["cmd", "/c", "start", "", "chrome"]]),
    "open_vscode": lambda command, context: open_app(context, "vscode", [["code.cmd"], ["Code.exe"]]),
    "play_music": play_music,
    "media_next": lambda command, context: media_next(context),
    "media_play_pause": lambda command, context: media_play_pause(context),
    "open_calculator": lambda command, context: open_app(context, "calculator", [["calc.exe"]]),
    "open_notepad": lambda command, context: open_app(context, "notepad", [["notepad.exe"]]),
    "search_google": search_google,
    "volume_up": lambda command, context: volume_up(context),
    "volume_down": lambda command, context: volume_down(context),
    "volume_mute": lambda command, context: volume_mute(context),
    "take_screenshot": lambda command, context: take_screenshot(context),
    "lock_screen": lambda command, context: lock_screen(context),
    "open_wifi_settings": lambda command, context: open_windows_setting(context, "ms-settings:network-wifi", "Wi-Fi sozlamalari ochilyapti."),
    "open_bluetooth_settings": lambda command, context: open_windows_setting(context, "ms-settings:bluetooth", "Bluetooth sozlamalari ochilyapti."),
    "sleep_computer": lambda command, context: sleep_computer(context),
    "shutdown_computer": lambda command, context: shutdown_computer(context),
    "restart_computer": lambda command, context: restart_computer(context),
}


def list_tools():
    return TOOL_SCHEMAS.copy()


def get_tool_schema(tool_name):
    for schema in TOOL_SCHEMAS:
        if schema["name"] == tool_name:
            return schema.copy()
    return None


def execute_tool(tool_name, command, context):
    handler = TOOL_HANDLERS.get(tool_name)
    if handler is None:
        log(context, f"unknown tool: {tool_name}")
        speak(context, f"{tool_name} nomli tool topilmadi.")
        return

    schema = get_tool_schema(tool_name) or {"dangerous": False}
    log(context, f"executing tool: {tool_name} | dangerous: {schema.get('dangerous', False)}")
    handler(command, context)


def detect_intent(command):
    command = normalize_command(command)
    for rule in INTENT_RULES:
        if contains_any(command, rule["keywords"]):
            intent_name = rule["name"]
            return {
                "name": intent_name,
                "confidence": 1.0,
                "tool": INTENT_TO_TOOL.get(intent_name),
                "entities": {"raw_text": command},
            }

    return {"name": "AI_CHAT", "confidence": 0.0, "tool": None, "entities": {"raw_text": command}}


def handle_command(command, context, allow_ai=True):
    command = normalize_command(command)

    if not command:
        return True

    context["remember_command"](command)
    intent = detect_intent(command)
    intent_name = intent["name"]
    tool_name = intent.get("tool")
    log(context, f"handling command: {command} | intent: {intent_name} | tool: {tool_name}")

    if intent_name == "EXIT":
        speak(context, "Xayr, yaxshi qoling.")
        return False

    if tool_name:
        execute_tool(tool_name, command, context)
    elif allow_ai:
        context["ask_ai"](command)
    else:
        log(context, f"ignored non-local command without wake word: {command}")

    return True


