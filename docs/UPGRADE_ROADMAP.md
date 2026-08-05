# Jarvis Upgrade Roadmap

## Hozir qo'shilganlar

- SQLite memory qo'shildi: `memory_store.py` va `data/jarvis_memory.sqlite3`.

- `speech_optimizer.py` javob matnini pyttsx3 ovoziga moslaydi.
- `commands.py` ichida `detect_intent()` bor: gapni intent nomiga aylantiradi.
- `TOOL_SCHEMAS`, `TOOL_HANDLERS`, `execute_tool()` orqali birinchi tool system qo'shildi.
- `SEARCH_YOUTUBE` intenti qo'shildi: `youtube da java dars top` kabi gaplarni YouTube qidiruvga yuboradi.
- Loglarda endi command bilan birga intent ham yoziladi.

## Keyingi katta upgrade'lar

### Wake word engine

Hozir wake word text matching orqali ishlaydi. Professional variant uchun:

- Porcupine Wake Word
- OpenWakeWord

Bu alohida audio loop talab qiladi: mikrofon doim tinglanadi, faqat wake word topilganda asosiy assistant ishga tushadi.

### Realtime voice

Hozirgi pipeline:

```text
Mikrofon -> SpeechRecognition -> text -> OpenAI chat -> text -> pyttsx3
```

Keyingi optimal pipeline:

```text
Mikrofon -> Realtime API -> model -> ovoz
```

Bu tezroq va tabiiyroq bo'ladi, lekin WebSocket yoki WebRTC arxitektura talab qiladi.

### Kuchli memory

Hozir SQLite memory bor. `memory.json` faqat migration manbai sifatida qoldi. Keyingi bosqich:

- SQLite - lokal va oddiy
- PostgreSQL - katta loyiha uchun
- pgvector yoki embeddings - semantik xotira uchun

### Tool system

Hozir commandlar intent orqali tool funksiyalariga boradi va har bir tool schema bilan yozila boshlandi. Keyingi bosqichda bu schema LLM tool calling formatiga moslanadi:

- `open_app`
- `search_web`
- `take_screenshot`
- `write_note`
- `create_reminder`
- `summarize_pdf`

Keyin LLM javob berishdan oldin kerakli toolni tanlay oladi.



## Speech input keyingi yaxshilashlar

Hozir Google SpeechRecognition barqaror subprocess timeout bilan ishlaydi. Keyingi kuchli variantlar:

- OpenAI `gpt-4o-transcribe` - sifatliroq STT, internet va API key kerak.
- `faster-whisper` - lokal/offline STT, GPU/CPU resurs talab qiladi.
- Vosk - yengilroq offline STT, lekin o'zbekcha sifati cheklangan bo'lishi mumkin.

