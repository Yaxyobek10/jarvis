import json
import sqlite3
from pathlib import Path


class MemoryStore:
    def __init__(self, db_path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(exist_ok=True)
        self.connection = sqlite3.connect(self.db_path)
        self.connection.row_factory = sqlite3.Row
        self.initialize()

    def initialize(self):
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS conversation_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS command_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                command TEXT NOT NULL UNIQUE,
                usage_count INTEGER NOT NULL DEFAULT 1,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        self.connection.commit()

    def close(self):
        self.connection.close()

    def get_setting(self, key, default=None):
        row = self.connection.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        if row is None:
            return default

        try:
            return json.loads(row["value"])
        except json.JSONDecodeError:
            return row["value"]

    def set_setting(self, key, value):
        serialized = json.dumps(value, ensure_ascii=False)
        self.connection.execute(
            """
            INSERT INTO settings (key, value, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(key) DO UPDATE SET
                value = excluded.value,
                updated_at = CURRENT_TIMESTAMP
            """,
            (key, serialized),
        )
        self.connection.commit()

    def add_command(self, command):
        if not command:
            return

        self.connection.execute(
            """
            INSERT INTO command_history (command, usage_count, updated_at)
            VALUES (?, 1, CURRENT_TIMESTAMP)
            ON CONFLICT(command) DO UPDATE SET
                usage_count = usage_count + 1,
                updated_at = CURRENT_TIMESTAMP
            """,
            (command,),
        )
        self.connection.commit()

    def get_common_commands(self, limit=30):
        rows = self.connection.execute(
            """
            SELECT command FROM command_history
            ORDER BY updated_at DESC, id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [row["command"] for row in rows]

    def add_conversation_message(self, role, content):
        if not content:
            return

        self.connection.execute(
            """
            INSERT INTO conversation_messages (role, content)
            VALUES (?, ?)
            """,
            (role, content),
        )
        self.connection.commit()

    def get_conversation_history(self, limit=12):
        rows = self.connection.execute(
            """
            SELECT role, content FROM conversation_messages
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        rows.reverse()
        return [{"role": row["role"], "content": row["content"]} for row in rows]

    def clear_conversation_history(self):
        self.connection.execute("DELETE FROM conversation_messages")
        self.connection.commit()

    def export_memory(self):
        return {
            "user_name": self.get_setting("user_name", "Yaxyobek"),
            "favorite_music": self.get_setting("favorite_music", "uzbek music"),
            "frequent_sites": self.get_setting(
                "frequent_sites",
                {"youtube": "https://youtube.com", "google": "https://google.com"},
            ),
            "common_commands": self.get_common_commands(),
            "conversation_history": self.get_conversation_history(50),
        }

    def migrate_from_json(self, json_path, defaults):
        json_path = Path(json_path)
        data = defaults.copy()

        if json_path.exists():
            try:
                with json_path.open("r", encoding="utf-8") as file:
                    loaded = json.load(file)
                data.update(loaded)
            except (OSError, json.JSONDecodeError):
                pass

        for key in ["user_name", "favorite_music", "frequent_sites"]:
            if self.get_setting(key) is None:
                self.set_setting(key, data.get(key, defaults.get(key)))

        for command in data.get("common_commands", []):
            self.add_command(command)

        if not self.get_conversation_history(1):
            for message in data.get("conversation_history", []):
                role = message.get("role")
                content = message.get("content")
                if role and content:
                    self.add_conversation_message(role, content)
