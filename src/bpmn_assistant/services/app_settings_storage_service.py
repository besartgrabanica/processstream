from datetime import datetime, timezone

from .db import connect as _connect

ACTIVE_MODEL_KEY = "active_model"


def _init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )


class AppSettingsStorageService:
    """
    Small key-value store for app-wide settings that only a superadmin may
    change (currently just the active LLM model). Key-value shape so future
    settings don't need another schema change.
    """

    def __init__(self) -> None:
        _init_db()

    def get_active_model(self) -> str | None:
        with _connect() as conn:
            row = conn.execute(
                "SELECT value FROM app_settings WHERE key = ?", (ACTIVE_MODEL_KEY,)
            ).fetchone()
        return row["value"] if row else None

    def set_active_model(self, model: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with _connect() as conn:
            conn.execute(
                """
                INSERT INTO app_settings (key, value, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
                """,
                (ACTIVE_MODEL_KEY, model, now),
            )
