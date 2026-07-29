import os
import sqlite3
from contextlib import contextmanager

DB_PATH = os.getenv("APP_DB_PATH") or os.getenv("DIAGRAMS_DB_PATH", "/app/data/diagrams.db")


@contextmanager
def connect():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()
