"""US-11: Als Küchenchef/in möchte ich zum Bestellschluss die Vorbestellungen pro Menü sehen."""
from conftest import TODAY, menu_id, set_time


def test_ak1_anzahl_vorbestellungen_pro_menue(app, kitchen, guest, guest2):
    guest.post("/api/preorders", json={"menu_id": menu_id(app, TODAY, "Vegi")})
    guest2.post("/api/preorders", json={"menu_id": menu_id(app, TODAY, "Vegi")})
    s = kitchen.get("/api/kitchen/summary").get_json()
    counts = {m["name"]: m["preorders"] for m in s["menus"]}
    assert counts == {"Fleisch": 0, "Vegi": 2}
    assert s["total_preorders"] == 2


def test_ak2_stornierte_zaehlen_nicht(app, kitchen, guest):
    order = guest.post("/api/preorders", json={"menu_id": menu_id(app, TODAY, "Vegi")}).get_json()
    guest.delete(f"/api/preorders/{order['id']}")
    assert kitchen.get("/api/kitchen/summary").get_json()["total_preorders"] == 0


def test_ak3_zahlen_sind_nach_bestellschluss_final(app, kitchen):
    assert kitchen.get("/api/kitchen/summary").get_json()["final"] is False
    set_time(app, "10:00")
    assert kitchen.get("/api/kitchen/summary").get_json()["final"] is True


def test_ak4_anderer_tag_waehlbar(app, kitchen):
    s = kitchen.get("/api/kitchen/summary?day=2026-11-25").get_json()
    assert s["day"] == "2026-11-25" and len(s["menus"]) == 2
