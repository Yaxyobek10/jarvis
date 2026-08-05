import re


SPEECH_REPLACEMENTS = {
    "OpenAI": "Open A I",
    "API": "A P I",
    "GPT": "G P T",
    "TTS": "T T S",
    "STT": "S T T",
    "JSON": "J S O N",
    "SQL": "S Q L",
    "SQLite": "S Q Lite",
    "PostgreSQL": "Postgres Q L",
    "pgvector": "P G vector",
    "FastAPI": "Fast A P I",
    "WebRTC": "Web R T C",
    "WebSocket": "Web Socket",
    "GitHub": "Git Hab",
    "Python": "Payton",
    "JavaScript": "Java Skript",
    "TypeScript": "Tayp Skript",
    "VS Code": "V S Code",
    "Visual Studio Code": "Visual Studio Code",
    "Chrome": "Krom",
    "Telegram": "Telegram",
    "Wi-Fi": "Vay Fay",
    "Bluetooth": "Blutus",
    "URL": "U R L",
}


def optimize_for_speech(text):
    """Make assistant text easier for pyttsx3 to read aloud."""
    if not text:
        return ""

    optimized = str(text)

    for source, replacement in SPEECH_REPLACEMENTS.items():
        optimized = re.sub(rf"\b{re.escape(source)}\b", replacement, optimized)

    optimized = re.sub(r"https?://\S+", "link", optimized)

    optimized = optimized.replace("`", "")
    optimized = optimized.replace("*", "")
    optimized = optimized.replace("_", " ")
    optimized = optimized.replace("#", "")
    optimized = optimized.replace("->", " dan ")
    optimized = optimized.replace("=>", " demak ")
    optimized = optimized.replace("/", " yoki ")

    optimized = re.sub(r"\b([A-Z])\.([A-Z])\b", r"\1 \2", optimized)
    optimized = re.sub(r"\s+", " ", optimized)

    return optimized.strip()

