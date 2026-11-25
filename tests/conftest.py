"""Gemeinsame Test-Fixtures.

Die Tests laufen mit einer festen Uhr: Dienstag, 24.11.2026, 09:00 Uhr (Bestellschluss 10:00).
Testdaten: Kantine «Test AG» (Domain test-ag.ch) mit Menüs für die Woche 23.–27.11.2026.
"""
from datetime import date, datetime, time, timedelta

import pytest

from app import create_app
from app.db import get_db, init_db

TODAY = date(2026, 11, 24)            # Dienstag
MONDAY = TODAY - timedelta(days=1)
DOMAIN = "test-ag.ch"


@pytest.fixture
def app(tmp_path):
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "nur-fuer-tests",
        "DEMO_MODE": True,
        "DATABASE": str(tmp_path / "test.sqlite"),
        "FIXED_NOW": datetime.combine(TODAY, time(9, 0)),
    })
    with app.app_context():
        init_db()
        _insert_test_data(get_db())
    return app


def _insert_test_data(db):
    ts = datetime.combine(TODAY, time(7, 0)).isoformat()
    db.execute("INSERT INTO canteen (id, name, email_domain, order_cutoff) VALUES (1, 'Test AG', ?, '10:00')", (DOMAIN,))
    db.execute("INSERT INTO canteen (id, name, email_domain, order_cutoff) VALUES (2, 'Andere AG', 'andere.ch', '10:00')")
    for email, name, role, canteen in [
        (f"kueche@{DOMAIN}", "Küche", "kitchen", 1),
        (f"kasse@{DOMAIN}", "Kasse", "cashier", 1),
        (f"anna@{DOMAIN}", "Anna", "guest", 1),
        (f"ben@{DOMAIN}", "Ben", "guest", 1),
        ("kueche@andere.ch", "Fremde Küche", "kitchen", 2),
    ]:
        db.execute("INSERT INTO user (email, name, role, canteen_id, created_at) VALUES (?, ?, ?, ?, ?)",
                   (email, name, role, canteen, ts))
    # Pro Tag (Mo–Fr) zwei Menüs: Fleisch (CHF 14.50) und Vegi (CHF 12.90)
    for i in range(5):
        day = (MONDAY + timedelta(days=i)).isoformat()
        db.execute("INSERT INTO menu (canteen_id, day, name, description, price_cents, allergens, created_at) "
                   "VALUES (1, ?, 'Fleisch', 'Pouletbrust, Reis', 1450, 'milch,sellerie', ?)", (day, ts))
        db.execute("INSERT INTO menu (canteen_id, day, name, description, price_cents, allergens, created_at) "
                   "VALUES (1, ?, 'Vegi', 'Gemüsecurry', 1290, '', ?)", (day, ts))
    # Menü der anderen Kantine (darf für Test AG unsichtbar sein)
    db.execute("INSERT INTO menu (canteen_id, day, name, description, price_cents, allergens, created_at) "
               "VALUES (2, ?, 'Fremdes Menü', '', 1000, '', ?)", (TODAY.isoformat(), ts))


# ---------------------------------------------------------------- Helfer

def menu_id(app, day: date, name: str, canteen_id: int = 1) -> int:
    with app.app_context():
        return get_db().execute("SELECT id FROM menu WHERE day = ? AND name = ? AND canteen_id = ?",
                                (day.isoformat(), name, canteen_id)).fetchone()[0]


def set_time(app, hhmm: str, day: date = TODAY):
    app.config["FIXED_NOW"] = datetime.combine(day, datetime.strptime(hhmm, "%H:%M").time())


def login(app, email: str):
    """Kompletter Magic-Link-Ablauf (US-05) und Rückgabe eines eingeloggten Test-Clients."""
    client = app.test_client()
    res = client.post("/api/auth/request-link", json={"email": email})
    assert res.status_code == 200, res.get_json()
    verify = client.get(res.get_json()["demo_link"])
    assert verify.status_code == 302 and "fehler" not in verify.headers["Location"]
    return client


@pytest.fixture
def guest(app):
    return login(app, f"anna@{DOMAIN}")


@pytest.fixture
def guest2(app):
    return login(app, f"ben@{DOMAIN}")


@pytest.fixture
def kitchen(app):
    return login(app, f"kueche@{DOMAIN}")


@pytest.fixture
def cashier(app):
    return login(app, f"kasse@{DOMAIN}")
