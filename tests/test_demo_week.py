"""Demo-Daten veralten nicht: Eine leere aktuelle Woche übernimmt die Menüs der letzten Demo-Woche."""
from datetime import date, datetime, time, timedelta

from app.db import get_db
from app.seed import ensure_current_week_menus
from conftest import MONDAY, login

NEXT_MONDAY = MONDAY + timedelta(days=7)


def _menus_in_week(monday: date):
    return get_db().execute("SELECT day, name FROM menu WHERE canteen_id = 1 AND day BETWEEN ? AND ? ORDER BY day, id",
                            (monday.isoformat(), (monday + timedelta(days=4)).isoformat())).fetchall()


def test_leere_woche_uebernimmt_menues_der_vorwoche(app):
    with app.app_context():
        assert ensure_current_week_menus(get_db(), NEXT_MONDAY + timedelta(days=1)) == 11   # 10 Test AG + 1 andere Kantine
        copied = _menus_in_week(NEXT_MONDAY)
        assert [r["name"] for r in copied[:2]] == ["Fleisch", "Vegi"]
        assert copied[0]["day"] == NEXT_MONDAY.isoformat()


def test_woche_mit_menues_bleibt_unveraendert(app):
    with app.app_context():
        assert ensure_current_week_menus(get_db(), MONDAY) == 0
        assert ensure_current_week_menus(get_db(), NEXT_MONDAY) > 0
        assert ensure_current_week_menus(get_db(), NEXT_MONDAY) == 0   # kein zweites Mal kopieren


def test_greift_automatisch_beim_ersten_aufruf_der_woche(app):
    app.config["FIXED_NOW"] = datetime.combine(NEXT_MONDAY + timedelta(days=2), time(9, 0))
    guest = login(app, "anna@test-ag.ch")
    days = guest.get("/api/menus").get_json()["days"]
    assert all(len(d["menus"]) == 2 for d in days)
