"""Unit-Tests der reinen Geschäftsregeln (app/rules.py)."""
import re
from datetime import date, datetime

from app import rules


def test_bestellschluss_ist_exklusiv():
    day = date(2026, 11, 24)
    assert rules.ordering_open(datetime(2026, 11, 24, 9, 59), day, "10:00")
    assert not rules.ordering_open(datetime(2026, 11, 24, 10, 0), day, "10:00")
    assert rules.ordering_open(datetime(2026, 11, 23, 18, 0), day, "10:00")   # Vortag
    assert not rules.ordering_open(datetime(2026, 11, 25, 8, 0), day, "10:00")  # Folgetag


def test_rettungspreis_wird_auf_10_rappen_gerundet():
    assert rules.rescue_price_cents(1450, 50) == 730   # 7.25 -> 7.30
    assert rules.rescue_price_cents(1290, 50) == 650   # 6.45 -> 6.50 (kaufmännisch, nicht 6.40)
    assert rules.rescue_price_cents(1290, 30) == 900   # 9.03 -> 9.00
    assert rules.rescue_price_cents(1000, 90) == 100


def test_abholcode_format():
    code = rules.new_pickup_code("V")
    assert re.fullmatch(r"V-[2-9A-HJKMNP-Z]{6}", code)
    assert not set(code[2:]) & set("01OIL")


def test_code_normalisierung():
    assert rules.normalize_code(" v-abc234 ") == "V-ABC234"
    assert rules.normalize_code("vabc234") == "V-ABC234"
    assert rules.normalize_code("R ABC 234") == "R-ABC234"


def test_anzeigename_aus_email():
    assert rules.display_name_from_email("anna.muster@firma.ch") == "Anna Muster"
    assert rules.display_name_from_email("ben_keller-meier@firma.ch") == "Ben Keller Meier"
