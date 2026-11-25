"""US-01: Als Gast möchte ich den Wochen-Menüplan mit Preisen und Allergenen sehen."""
from conftest import MONDAY, TODAY


def test_ak1_wochenplan_zeigt_montag_bis_freitag(guest):
    plan = guest.get("/api/menus").get_json()
    assert plan["week_start"] == MONDAY.isoformat()
    assert len(plan["days"]) == 5
    assert all(len(d["menus"]) == 2 for d in plan["days"])


def test_ak2_menue_enthaelt_preis_und_allergene(guest):
    menu = guest.get("/api/menus").get_json()["days"][1]["menus"][0]
    assert menu["name"] == "Fleisch"
    assert menu["price_cents"] == 1450
    assert menu["allergens"] == ["milch", "sellerie"]


def test_ak3_bestellstatus_pro_tag(guest):
    days = {d["date"]: d for d in guest.get("/api/menus").get_json()["days"]}
    assert days[MONDAY.isoformat()]["ordering_open"] is False   # gestern
    assert days[TODAY.isoformat()]["ordering_open"] is True     # heute 09:00 < 10:00


def test_ak4_wochen_navigation(guest):
    plan = guest.get("/api/menus?week=2026-12-02").get_json()
    assert plan["week_start"] == "2026-11-30"
    assert all(d["menus"] == [] for d in plan["days"])
    assert plan["prev_week"] == MONDAY.isoformat()


def test_ak5_nur_menues_der_eigenen_kantine(guest):
    names = {m["name"] for d in guest.get("/api/menus").get_json()["days"] for m in d["menus"]}
    assert "Fremdes Menü" not in names


def test_allergen_liste_verfuegbar(app):
    assert len(app.test_client().get("/api/meta").get_json()["allergens"]) == 14
