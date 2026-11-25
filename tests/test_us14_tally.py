"""US-14: Als Küchenchef/in möchte ich produzierte, ausgegebene und entsorgte Portionen erfassen."""
from datetime import timedelta

from conftest import TODAY, menu_id, set_time


def _entries(app, produced=40, issued=35, wasted=5):
    return [{"menu_id": menu_id(app, TODAY, "Fleisch"), "produced": produced, "issued": issued, "wasted": wasted},
            {"menu_id": menu_id(app, TODAY, "Vegi"), "produced": 30, "issued": 30, "wasted": 0}]


def test_ak1_tageswerte_speichern_und_anzeigen(app, kitchen):
    assert kitchen.put("/api/kitchen/tally", json={"day": TODAY.isoformat(), "entries": _entries(app)}).status_code == 200
    rows = {e["menu_name"]: e for e in kitchen.get("/api/kitchen/tally").get_json()["entries"]}
    assert (rows["Fleisch"]["produced"], rows["Fleisch"]["issued"], rows["Fleisch"]["wasted"]) == (40, 35, 5)
    assert rows["Fleisch"]["saved"] is True


def test_ak2_werte_ueberschreiben(app, kitchen):
    kitchen.put("/api/kitchen/tally", json={"day": TODAY.isoformat(), "entries": _entries(app)})
    kitchen.put("/api/kitchen/tally", json={"day": TODAY.isoformat(), "entries": _entries(app, 50, 44, 6)})
    rows = {e["menu_name"]: e for e in kitchen.get("/api/kitchen/tally").get_json()["entries"]}
    assert rows["Fleisch"]["produced"] == 50


def test_ak3_plausibilitaet(app, kitchen):
    day = TODAY.isoformat()
    res = kitchen.put("/api/kitchen/tally", json={"day": day, "entries": _entries(app, 10, 8, 5)})
    assert res.status_code == 400 and "grösser als Produziert" in res.get_json()["error"]
    assert kitchen.put("/api/kitchen/tally", json={"day": day, "entries": _entries(app, 10, -1, 0)}).status_code == 400
    assert kitchen.put("/api/kitchen/tally", json={"day": day, "entries": _entries(app, "x", 1, 0)}).status_code == 400


def test_ak4_keine_erfassung_fuer_zukuenftige_tage(app, kitchen):
    tomorrow = TODAY + timedelta(days=1)
    entries = [{"menu_id": menu_id(app, tomorrow, "Fleisch"), "produced": 1, "issued": 1, "wasted": 0}]
    assert kitchen.put("/api/kitchen/tally", json={"day": tomorrow.isoformat(), "entries": entries}).status_code == 400


def test_ak5_app_ausgaben_als_vorschlag(app, kitchen, guest, cashier):
    code = guest.post("/api/preorders", json={"menu_id": menu_id(app, TODAY, "Vegi")}).get_json()["pickup_code"]
    set_time(app, "12:00")
    cashier.post(f"/api/pickup/{code}/confirm")
    rows = {e["menu_name"]: e for e in kitchen.get("/api/kitchen/tally").get_json()["entries"]}
    assert rows["Vegi"]["app_issued"] == 1
