"""Reine Geschäftsregeln ohne Datenbank. Einfach zu testen (tests/test_rules.py)."""
import secrets
from datetime import date, datetime, time

# Ohne verwechselbare Zeichen (0/O, 1/I/L), damit Codes auch vorgelesen werden können
CODE_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"
CODE_LENGTH = 6
PREFIX_PREORDER = "V"   # Vorbestellung
PREFIX_RESCUE = "R"     # Rettung


def cutoff_datetime(day: date, cutoff: str) -> datetime:
    hh, mm = (int(x) for x in cutoff.split(":"))
    return datetime.combine(day, time(hh, mm))


def ordering_open(now: datetime, day: date, cutoff: str) -> bool:
    """Vorbestellen/Ändern/Stornieren ist bis (exklusive) Bestellschluss am Menütag möglich."""
    return now < cutoff_datetime(day, cutoff)


def rescue_price_cents(price_cents: int, discount_pct: int) -> int:
    """Reduzierter Preis, kaufmännisch (x.5 aufwärts) auf 10 Rappen gerundet.

    Bewusst Ganzzahl-Arithmetik: Pythons round() rundet x.5 zur geraden Zahl
    («Banker's Rounding») – das ergab im Test CHF 7.20 statt 7.30 (siehe Testbericht, Bug B-01).
    """
    hundredths_of_cent = price_cents * (100 - discount_pct)        # Einheit: 1/100 Rappen
    return (hundredths_of_cent + 500) // 1000 * 10


def new_pickup_code(prefix: str) -> str:
    body = "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))
    return f"{prefix}-{body}"


def normalize_code(raw: str) -> str:
    code = (raw or "").strip().upper().replace(" ", "")
    if len(code) == CODE_LENGTH + 1 and code[0] in (PREFIX_PREORDER, PREFIX_RESCUE):
        code = f"{code[0]}-{code[1:]}"   # "VABC234" -> "V-ABC234"
    return code


def display_name_from_email(email: str) -> str:
    """anna.muster@firma.ch -> 'Anna Muster'"""
    local = email.split("@", 1)[0]
    parts = [p for p in local.replace("_", ".").replace("-", ".").split(".") if p]
    return " ".join(p.capitalize() for p in parts) or email
