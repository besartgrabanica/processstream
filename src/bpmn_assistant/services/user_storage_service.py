from datetime import datetime, timezone
from typing import Any

from .db import connect as _connect


def _init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )

        columns = {row["name"] for row in conn.execute("PRAGMA table_info(users)")}
        if "username" not in columns:
            conn.execute("ALTER TABLE users ADD COLUMN username TEXT")
            conn.execute(
                """
                UPDATE users
                SET username = lower(substr(email, 1, instr(email, '@') - 1))
                WHERE username IS NULL
                """
            )

        conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username ON users(username)"
        )


class UserStorageService:
    """
    Persists user accounts (email, hashed password, role, active flag).
    """

    def __init__(self) -> None:
        _init_db()

    def create_user(
        self,
        email: str,
        name: str,
        password_hash: str,
        role: str,
        username: str | None = None,
    ) -> int:
        now = datetime.now(timezone.utc).isoformat()
        username = (username or email.split("@")[0]).lower()

        with _connect() as conn:
            base_username = username
            suffix = 1
            while conn.execute(
                "SELECT 1 FROM users WHERE username = ?", (username,)
            ).fetchone():
                suffix += 1
                username = f"{base_username}{suffix}"

            cursor = conn.execute(
                """
                INSERT INTO users (email, name, password_hash, role, username, is_active, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, 1, ?, ?)
                """,
                (email, name, password_hash, role, username, now, now),
            )
            return cursor.lastrowid

    def get_by_id(self, user_id: int) -> dict[str, Any] | None:
        with _connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return dict(row) if row else None

    def get_by_email(self, email: str) -> dict[str, Any] | None:
        with _connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        return dict(row) if row else None

    def get_by_username(self, username: str) -> dict[str, Any] | None:
        with _connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE username = ?", (username.lower(),)
            ).fetchone()
        return dict(row) if row else None

    def get_by_identifier(self, identifier: str) -> dict[str, Any] | None:
        """
        Look up a user by email or username - login accepts either.
        """
        return self.get_by_email(identifier) or self.get_by_username(identifier)

    def list_users(self) -> list[dict[str, Any]]:
        with _connect() as conn:
            rows = conn.execute(
                "SELECT id, email, username, name, role, is_active, created_at, updated_at "
                "FROM users ORDER BY created_at ASC"
            ).fetchall()
            return [dict(row) for row in rows]

    def update_user(
        self,
        user_id: int,
        *,
        role: str | None = None,
        is_active: bool | None = None,
    ) -> bool:
        fields = []
        params: list[Any] = []

        if role is not None:
            fields.append("role = ?")
            params.append(role)

        if is_active is not None:
            fields.append("is_active = ?")
            params.append(1 if is_active else 0)

        if not fields:
            return False

        fields.append("updated_at = ?")
        params.append(datetime.now(timezone.utc).isoformat())
        params.append(user_id)

        with _connect() as conn:
            cursor = conn.execute(
                f"UPDATE users SET {', '.join(fields)} WHERE id = ?", params
            )
            return cursor.rowcount > 0

    def count_users(self) -> int:
        with _connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS count FROM users").fetchone()
            return row["count"]

    def delete_user(self, user_id: int) -> bool:
        with _connect() as conn:
            cursor = conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
            return cursor.rowcount > 0
