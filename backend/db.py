"""SQLite setup and request connections."""
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from flask import current_app, g

from passwords import rehash_plaintext_passwords

DB_PATH = Path(os.environ.get("DATABASE_PATH", Path(__file__).parent / "marketplace.db"))

# Same statement as in schema.sql. init_db skips schema.sql for databases that already exist,
# so it runs this one directly to give older databases the table too.
SESSIONS_TABLE = """CREATE TABLE IF NOT EXISTS sessions (
    token VARCHAR(64) PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    created_at TIMESTAMP NOT NULL DEFAULT (datetime('now')),
    expires_at TIMESTAMP NOT NULL
)"""


def connect(path):
    """Open a connection with foreign keys enabled."""
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(path=DB_PATH):
    """Create and seed a new database; leave existing records alone."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with closing(connect(path)) as conn:
        with conn:
            if conn.execute("SELECT name FROM sqlite_master WHERE name = 'users'").fetchone():
                # Older databases lack the sessions table and stored plaintext passwords.
                conn.execute(SESSIONS_TABLE)
                rehash_plaintext_passwords(conn)
                return
            scripts = [Path(__file__).with_name(name).read_text(encoding="utf-8")
                       for name in ("schema.sql", "seed.sql")]
            # executescript commits pending transactions, so BEGIN belongs inside the script.
            conn.executescript("BEGIN IMMEDIATE;\n" + "\n".join(scripts) + "\nCOMMIT;")


def get_db():
    """Reuse one connection per request."""
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE"])
    return g.db


def close_db(_error=None):
    """Close the request connection."""
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def query(sql, params=(), one=False):
    """Fetch rows as dictionaries."""
    rows = get_db().execute(sql, params)
    if one:
        row = rows.fetchone()
        return dict(row) if row else None
    return [dict(row) for row in rows.fetchall()]


if __name__ == "__main__":
    init_db()
