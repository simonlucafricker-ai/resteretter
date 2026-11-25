"""US-10: Als Küchenchef/in möchte ich Menüs erfassen und aus Vorwochen kopieren."""
from datetime import timedelta

from conftest import MONDAY, TODAY, menu_id

NEXT_MONDAY = MONDAY + timedelta(days=7)
VALID = {"day": (TODAY + timedelta(days=1)).isoformat(), "name": "Pasta", "description": "Penne all'arrabbiata",
         "price_chf": "11.50", "allergens": ["gluten"]}


def test_ak1_menue_erfassen(kitchen, guest):
    res = kitchen.post("/api/menus", json=VALID)
    assert res.status_code == 201
    assert res.get_json()["price_cents"] == 1150
    # Gäste sehen das neue Menü sofort im Wochenplan
    names = [m["name"] for d in guest.get("/api/menus").get_json()["days"] for m in d["menus"]]
    assert "Pasta" in names


def test_ak2_pflichtfelder_und_plausibilitaet(kitchen):
    assert kitchen.post("/api/menus", json={**VALID, "name": " "}).status_code == 400
    assert kitchen.post("/api/menus", json={**VALID, "price_chf": "abc"}).status_code == 400
    assert kitchen.post("/api/menus", json={**VALID, "price_chf": "-1"}).status_code == 400
    assert kitchen.post("/api/menus", json={**VALID, "allergens": ["nuss"]}).status_code == 400
    assert kitchen.post("/api/menus", json={**VALID, "day": MONDAY.isoformat()}).status_code == 400       # Vergangenheit
    assert kitchen.post("/api/menus", json={**VALID, "day": "2026-11-28"}).status_code == 400             # Samstag


def test_ak3_menue_bearbeiten(app, kitchen):
    mid = menu_id(app, TODAY + timedelta(days=1), "Vegi")
    res = kitchen.put(f"/api/menus/{mid}", json={**VALID, "name": "Vegi deluxe"})
    assert res.status_code == 200 and res.get_json()["name"] == "Vegi deluxe"


def test_ak4_vorwoche_kopieren(kitchen):
    res = kitchen.post("/api/menus/copy-week", json={"source_week": MONDAY.isoformat(), "target_week": NEXT_MONDAY.isoformat()})
    assert res.get_json() == {"copied": 10, "skipped": 0}
    plan = kitchen.get(f"/api/menus?week={NEXT_MONDAY.isoformat()}").get_json()
    assert all(len(d["menus"]) == 2 for d in plan["days"])
    # zweites Kopieren erzeugt keine Duplikate
    again = kitchen.post("/api/menus/copy-week", json={"source_week": MONDAY.isoformat(), "target_week": NEXT_MONDAY.isoformat()})
    assert again.get_json() == {"copied": 0, "skipped": 10}


def test_ak4_kopieren_ueberspringt_vergangene_tage(kitchen):
    # Vorwoche -> aktuelle Woche: Montag (gestern) wird übersprungen, Rest ist schon vorhanden
    kitchen.post("/api/menus/copy-week", json={"source_week": MONDAY.isoformat(), "target_week": NEXT_MONDAY.isoformat()})
    res = kitchen.post("/api/menus/copy-week", json={"source_week": NEXT_MONDAY.isoformat(), "target_week": MONDAY.isoformat()})
    assert res.get_json()["copied"] == 0


def test_ak5_menue_mit_bestellungen_nicht_loeschbar(app, kitchen, guest):
    mid = menu_id(app, TODAY, "Vegi")
    guest.post("/api/preorders", json={"menu_id": mid})
    assert kitchen.delete(f"/api/menus/{mid}").status_code == 409
    free = menu_id(app, TODAY + timedelta(days=1), "Fleisch")
    assert kitchen.delete(f"/api/menus/{free}").status_code == 200


def test_fremde_kantine_kann_menue_nicht_aendern(app):
    from conftest import login
    other = login(app, "kueche@andere.ch")
    mid = menu_id(app, TODAY + timedelta(days=1), "Vegi")
    assert other.put(f"/api/menus/{mid}", json=VALID).status_code == 404
