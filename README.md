# Jarvis Voice Assistant

Python orqali ishlaydigan oddiy ovozli yordamchi.

## O'rnatish

```powershell
cd C:\Users\User\Desktop\jarvis
pip install -r requirements.txt
```

## Ishga tushirish

```powershell
python jarvis.py
```

## OpenAI API key

AI javoblari ishlashi uchun yangi API key qo'ying:

```powershell
$env:OPENAI_API_KEY="YANGI_API_KEY"
python jarvis.py
```

API key maxfiy. Uni GitHub'ga yoki chatga yubormang.

## Buyruqlar

- `Jarvis suhbatlashamiz`
- `Suhbatni tugat`
- `Xotirani tozala`
- `Jarvis soat nechi`
- `Jarvis bugun nima kun`
- `Jarvis youtube och`
- `Jarvis musiqa qoy`
- `Jarvis sevimli musiqa uzbek pop`
- `Jarvis Python tutorial qidir`
- `Jarvis kalkulyator`
- `Jarvis bloknot`
- `Jarvis telegram`
- `Jarvis chrome`
- `Jarvis vs code`
- `Jarvis ovozni oshir`
- `Jarvis ovozni pasaytir`
- `Jarvis skrinshot`
- `Jarvis ekranni qulfla`
- `Jarvis wifi`
- `Jarvis bluetooth`
- `Jarvis uyqu rejimi`
- `Jarvis keyingi`
- `Jarvis pauza`
- `Jarvis toxta`

## Fayllar

- `jarvis.py` - asosiy ishga tushirish, ovoz, OpenAI, config, memory va log.
- `commands.py` - barcha buyruqlar shu yerda.
- `config.json` - ism, wake word, til, browser, musiqa sayti va app sozlamalari.
- `memory.json` - eski xotira fayli va birinchi migration manbai.
- `memory_store.py` - SQLite bilan ishlaydigan xotira qatlami.
- `data/jarvis_memory.sqlite3` - asosiy lokal xotira bazasi, GitHubga chiqmaydi.
- `logs/jarvis.log` - dastur eshitgan buyruqlar va xatolar.

## Suhbat rejimi

AI bilan bemalol gaplashish uchun:

```text
Jarvis suhbatlashamiz
```

Shundan keyin har safar `Jarvis` deyish shart emas. Oddiy gapiring:

```text
bugun kayfiyatim yaxshi emas
menga motivatsiya ber
pythonni qanday o'rgansam bo'ladi
```

Suhbatni tugatish:

```text
suhbatni tugat
```

Suhbat tarixini tozalash:

```text
xotirani tozala
```


## Yangi arxitektura qismlari

- `speech_optimizer.py` - Jarvis javobini ovozda yaxshiroq o'qilishi uchun moslaydi.
- `detect_intent()` - foydalanuvchi gapini intentga ajratadi, masalan `SEARCH_YOUTUBE` yoki `VOLUME_UP`.
- `TOOL_SCHEMAS`, `TOOL_HANDLERS`, `execute_tool()` - intentni aniq toolga ulaydi va bajaradi.
- `docs/UPGRADE_ROADMAP.md` - wake word engine, Realtime API, vector memory va tool system uchun keyingi reja.


## SQLite memory

Jarvis endi asosiy xotirani `data/jarvis_memory.sqlite3` ichida saqlaydi. `memory.json` birinchi ishga tushishda migration uchun ishlatiladi.

SQLite ichida:

- `settings` - ism, sevimli musiqa, tez-tez ishlatiladigan saytlar.
- `conversation_messages` - AI suhbat tarixi.
- `command_history` - ishlatilgan buyruqlar va necha marta ishlatilgani.

Keyingi bosqichda vector DB qo'shish mumkin. Eng oson yo'l: SQLite yoniga embeddings jadvali qo'shish yoki PostgreSQL + pgvector'ga ko'chish.
## Tool system

Jarvis endi buyruqni to'g'ridan-to'g'ri uzun `if/elif` bilan bajarmaydi. Oqim shunday:

```text
foydalanuvchi gapiradi
↓
detect_intent()
↓
intent nomi: VOLUME_UP
↓
tool nomi: volume_up
↓
execute_tool()
↓
Windows ovozi oshiriladi
```

Tool ro'yxati [commands.py](commands.py) ichidagi `TOOL_SCHEMAS`da turadi. Har bir tool uchun nom, tavsif, intent va xavfli/xavfsiz belgisi bor.
## Config sozlash

`config.json` ichida `apps` bo'limiga dasturlar pathini yozish mumkin:

```json
{
  "apps": {
    "telegram": "C:\\Users\\User\\AppData\\Roaming\\Telegram Desktop\\Telegram.exe",
    "chrome": "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
    "vscode": "C:\\Users\\User\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe"
  }
}
```



## ElevenLabs TTS

Tabiiyroq ovoz uchun ElevenLabs ishlatish mumkin. Buning uchun ElevenLabs dashboard'dan API key oling va `.env` ichiga yozing:

```env
ELEVENLABS_API_KEY=your_elevenlabs_api_key_here
```

Keyin `config.json` ichida provider'ni o'zgartiring:

```json
"tts_provider": "elevenlabs"
```

Agar `ELEVENLABS_API_KEY` bo'lmasa yoki `elevenlabs` package o'rnatilmagan bo'lsa, Jarvis avtomatik `pyttsx3`ga qaytadi.
## Ovoz va listening muammosi

Agar `Listening...` bir marta chiqib qotib qolgandek bo'lsa, endi terminalda qo'shimcha status chiqadi:

```text
Listening...
Recognizing...
Tushunmadim. Buyruqni yozing yoki Enter bosing:
```

Ovozlarni ko'rish:

```powershell
python list_voices.py
```

Keyin `config.json` ichida `voice_name`ga ovoz nomidan bir bo'lak yozing, masalan:

```json
"voice_name": "Zira"
```

`pyttsx3` Windows ovozlariga bog'liq. Tabiiy o'zbekcha ovoz uchun keyingi bosqichda OpenAI TTS yoki ElevenLabs kerak bo'ladi.

## Database

Hozir loyiha SQLite ishlatadi:

```text
data/jarvis_memory.sqlite3
```

Siz yozgan `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` kabi sozlamalar PostgreSQL uchun. Bu ham bo'ladi, lekin keyingi bosqich. Tavsiya qilingan yo'l:

```text
SQLite -> SQLite vector/embeddings -> PostgreSQL + pgvector
```

## Input mode

Mikrofon muammo qilsa `config.json` ichida text mode yoqish mumkin:

```json
"input_mode": "text"
```

Oddiy ovozli rejim:

```json
"input_mode": "voice"
```

Mikrofonlarni ko'rish:

```powershell
python list_microphones.py
```

Keyin kerakli indexni `config.json`ga yozing:

```json
"microphone_device_index": 1
```

Agar `null` bo'lsa, Windows default mikrofon ishlatiladi.

Listening barqarorligi uchun sozlamalar:

```json
"listen_timeout": 6,
"phrase_time_limit": 7,
"recognition_timeout": 8,
"ambient_noise_duration": 0.2
```
## Yaxshi tushunishi uchun

- Mikrofonga yaqinroq va aniq gapiring.
- Avval `Jarvis`, keyin buyruqni ayting.
- Qisqa buyruqlar yaxshiroq ishlaydi: `Jarvis musiqa`, `Jarvis soat nechi`.
- Shovqinli joyda SpeechRecognition so'zlarni noto'g'ri eshitishi mumkin.
- Oddiy buyruqlarni `Jarvis` demasdan ham aytish mumkin, masalan `soat nechi`.






