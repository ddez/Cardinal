"""Connexion SQLite et migrations."""

import sqlite3
from importlib.resources import files
from pathlib import Path

_MIGRATIONS = files("cardinal.infra.sqlite") / "migrations"


def connect(path: str | Path) -> sqlite3.Connection:
    """Ouvre la base. isolation_level=None : les transactions sont explicites."""
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=30, isolation_level=None)  # timeout = busy_timeout
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def migrate(conn: sqlite3.Connection) -> int:
    """Applique les migrations NNNN_*.sql pas encore passées. Retourne la version."""
    current = conn.execute("PRAGMA user_version").fetchone()[0]
    scripts = sorted((p for p in _MIGRATIONS.iterdir() if p.name.endswith(".sql")),
                     key=lambda p: p.name)
    for script in scripts:
        version = int(script.name.split("_", 1)[0])
        if version <= current:
            continue
        sql = script.read_text(encoding="utf-8")
        try:
            conn.executescript(f"BEGIN;\n{sql}\nPRAGMA user_version = {version};\nCOMMIT;")
        except sqlite3.Error:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
        current = version
    return current