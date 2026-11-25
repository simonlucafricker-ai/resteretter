"""Zentrale Uhr der App.

Alle Geschäftsregeln (Bestellschluss, Abholzeiten) fragen die Zeit hier ab. Dadurch können
- Tests eine feste Zeit setzen (config FIXED_NOW) und
- Sprint-Demos die Uhr verstellen (Demo-Modus, Versatz in der Tabelle `setting`),
ohne dass man bis 10:00 warten muss.

Die Uhr rechnet immer in Schweizer Zeit (config TIMEZONE, Standard Europe/Zurich).
Webserver laufen oft in UTC – ohne diese Umrechnung läge der Bestellschluss 1–2 Stunden daneben.
Der Demo-Versatz liegt in der Datenbank, damit alle Server-Prozesse dieselbe Demo-Zeit sehen.
"""
import sqlite3
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from flask import current_app

from .db import get_db
from .errors import ApiError

DEFAULT_TIMEZONE = "Europe/Zurich"
_OFFSET_KEY = "demo_clock_offset_s"


def real_now() -> datetime:
    """Echte aktuelle Zeit in der Zeitzone der Kantine (ohne tzinfo, wie in der DB gespeichert)."""
    tz = ZoneInfo(current_app.config.get("TIMEZONE", DEFAULT_TIMEZONE))
    return datetime.now(tz).replace(tzinfo=None, microsecond=0)


def now() -> datetime:
    fixed = current_app.config.get("FIXED_NOW")
    if fixed is not None:
        return fixed
    return real_now() + timedelta(seconds=demo_offset_s())


def demo_offset_s() -> int:
    if not current_app.config.get("DEMO_MODE"):
        return 0
    try:
        row = get_db().execute("SELECT value FROM setting WHERE key = ?", (_OFFSET_KEY,)).fetchone()
    except sqlite3.OperationalError:   # Tabelle existiert (noch) nicht
        return 0
    return int(row[0]) if row else 0


def set_demo_offset_s(seconds: int) -> None:
    get_db().execute(
        "INSERT INTO setting (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (_OFFSET_KEY, str(int(seconds))))


def today() -> date:
    return now().date()


def week_start(d: date) -> date:
    """Montag der Woche, in der d liegt."""
    return d - timedelta(days=d.weekday())


def parse_date(value, field: str = "Datum") -> date:
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError):
        raise ApiError(f"{field} ist ungültig (erwartet JJJJ-MM-TT).")


def parse_hhmm(value, field: str = "Uhrzeit"):
    try:
        return datetime.strptime(str(value), "%H:%M").time()
    except (TypeError, ValueError):
        raise ApiError(f"{field} ist ungültig (erwartet HH:MM).")
