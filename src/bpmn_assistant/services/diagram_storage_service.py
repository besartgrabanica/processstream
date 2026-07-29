import json
import sqlite3
from datetime import datetime, timezone
from typing import Any

from .db import connect as _connect


def _init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS diagrams (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                bpmn_xml TEXT NOT NULL,
                bpmn_json TEXT NOT NULL,
                message_history TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        # No migration framework exists for this schema-less sqlite3 app —
        # this is the lightweight idiom for adding columns to an
        # already-existing table: ALTER TABLE, swallow the duplicate-column
        # error on every subsequent startup.
        for column_def in ("nexus_document_id TEXT", "nexus_pushed_at TEXT"):
            try:
                conn.execute(f"ALTER TABLE diagrams ADD COLUMN {column_def}")
            except sqlite3.OperationalError:
                pass


class DiagramStorageService:
    """
    Persists BPMN diagrams (XML + JSON representation) along with the chat
    transcript that produced them, so users can browse and reopen previously
    generated diagrams. Any images the user attached during the conversation
    are already embedded as data URLs inside the messages, so storing the
    transcript verbatim is enough to keep them too.
    """

    def __init__(self) -> None:
        _init_db()

    def save_diagram(
        self,
        name: str,
        bpmn_xml: str,
        bpmn_json: list[dict[str, Any]],
        message_history: list[dict[str, Any]],
        nexus_document_id: str | None = None,
    ) -> int:
        created_at = datetime.now(timezone.utc).isoformat()
        nexus_pushed_at = created_at if nexus_document_id else None
        with _connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO diagrams
                    (name, bpmn_xml, bpmn_json, message_history, created_at, nexus_document_id, nexus_pushed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    name,
                    bpmn_xml,
                    json.dumps(bpmn_json),
                    json.dumps(message_history),
                    created_at,
                    nexus_document_id,
                    nexus_pushed_at,
                ),
            )
            return cursor.lastrowid

    def list_diagrams(self) -> list[dict[str, Any]]:
        with _connect() as conn:
            rows = conn.execute(
                "SELECT id, name, created_at FROM diagrams ORDER BY created_at DESC"
            ).fetchall()
            return [dict(row) for row in rows]

    def get_diagram(self, diagram_id: int) -> dict[str, Any] | None:
        with _connect() as conn:
            row = conn.execute(
                "SELECT * FROM diagrams WHERE id = ?", (diagram_id,)
            ).fetchone()

        if row is None:
            return None

        result = dict(row)
        result["bpmn_json"] = json.loads(result["bpmn_json"])
        result["message_history"] = json.loads(result["message_history"])
        return result

    def delete_diagram(self, diagram_id: int) -> bool:
        with _connect() as conn:
            cursor = conn.execute("DELETE FROM diagrams WHERE id = ?", (diagram_id,))
            return cursor.rowcount > 0
