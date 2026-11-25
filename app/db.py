"""SQLite-Zugriff: eine Verbindung pro Request, explizite Transaktionen."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from flask import current_app, g

SCHEMA = Path(__file__).with_name("schema.sql")


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        # isolation_level=None: Autocommit, Transaktionen steuern wir selbst mit transaction()
        conn = sqlite3.connect(current_app.config["DATABASE"], isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 5000")
        g.db = conn
    return g.db


def close_db(_exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


@contextmanager
def transaction(conn: sqlite3.Connection):
    """BEGIN IMMEDIATE sperrt die DB für andere Schreiber.

    So können z.B. zwei Gäste nicht gleichzeitig die letzte Restportion reservieren.
    """
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")


def init_db():
    get_db().executescript(SCHEMA.read_text(encoding="utf-8"))


def init_app(app):
    app.teardown_appcontext(close_db)
