import uuid
from datetime import datetime, timezone
from typing import Any

from .db import connect as _connect


def _init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS invitations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                token TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL,
                role TEXT NOT NULL,
                invited_by_id INTEGER,
                accepted_at TEXT,
                expires_at TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )


class InvitationStorageService:
    """
    Persists pending/accepted invitations, keyed by an opaque random token
    (not a signed JWT — a simple unique lookup key is enough here since
    invitations are single-use and time-boxed via expires_at).
    """

    def __init__(self) -> None:
        _init_db()

    def create_invitation(
        self, email: str, role: str, invited_by_id: int, expires_at: str
    ) -> str:
        token = uuid.uuid4().hex
        now = datetime.now(timezone.utc).isoformat()
        with _connect() as conn:
            conn.execute(
                """
                INSERT INTO invitations (token, email, role, invited_by_id, expires_at, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (token, email, role, invited_by_id, expires_at, now),
            )
        return token

    def get_by_token(self, token: str) -> dict[str, Any] | None:
        with _connect() as conn:
            row = conn.execute(
                "SELECT * FROM invitations WHERE token = ?", (token,)
            ).fetchone()
        return dict(row) if row else None

    def get_active_by_email(self, email: str) -> dict[str, Any] | None:
        now = datetime.now(timezone.utc).isoformat()
        with _connect() as conn:
            row = conn.execute(
                """
                SELECT * FROM invitations
                WHERE email = ? AND accepted_at IS NULL AND expires_at > ?
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (email, now),
            ).fetchone()
        return dict(row) if row else None

    def mark_accepted(self, token: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with _connect() as conn:
            conn.execute(
                "UPDATE invitations SET accepted_at = ? WHERE token = ?", (now, token)
            )

    def list_pending(self) -> list[dict[str, Any]]:
        now = datetime.now(timezone.utc).isoformat()
        with _connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM invitations
                WHERE accepted_at IS NULL AND expires_at > ?
                ORDER BY created_at DESC
                """,
                (now,),
            ).fetchall()
            return [dict(row) for row in rows]

    def get_by_id(self, invitation_id: int) -> dict[str, Any] | None:
        with _connect() as conn:
            row = conn.execute(
                "SELECT * FROM invitations WHERE id = ?", (invitation_id,)
            ).fetchone()
        return dict(row) if row else None

    def delete_by_id(self, invitation_id: int) -> bool:
        with _connect() as conn:
            cursor = conn.execute(
                "DELETE FROM invitations WHERE id = ?", (invitation_id,)
            )
            return cursor.rowcount > 0
