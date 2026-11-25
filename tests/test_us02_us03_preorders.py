"""US-02: Menü bis 10:00 vorbestellen. US-03: Vorbestellung bis Bestellschluss ändern oder stornieren."""
from datetime import timedelta

from conftest import MONDAY, TODAY, menu_id, set_time


# ---------------------------------------------------------------- US-02

def test_us02_ak1_vorbestellen_vor_bestellschluss(app, guest):
    res = guest.post("/api/preorders", json={"menu_id": menu_id(app, TODAY, "Vegi")})
    assert res.status_code == 201
    order = res.get_json()
    assert order["status"] == "active"
    assert order["menu"]["name"] == "Vegi"
    assert order["pickup_code"].startswith("V-")


def test_us02_ak2_nach_bestellschluss_nicht_mehr_moeglich(app, guest):
    set_time(app, "10:00")
    res = guest.post("/api/preorders", json={"menu_id": menu_id(app, TODAY, "Vegi")})
    assert res.status_code == 409
    assert "Bestellschluss" in res.get_json()["error"]


def test_us02_ak2_vergangene_tage_gesperrt(app, guest):
    res = guest.post("/api/preorders", json={"menu_id": menu_id(app, MONDAY, "Vegi")})
    assert res.status_code == 409


def test_us02_ak3_vorbestellen_fuer_kommende_tage(app, guest):
    set_time(app, "16:00")   # heute geschlossen, morgen offen
    res = guest.post("/api/preorders", json={"menu_id": menu_id(app, TODAY + timedelta(days=1), "Fleisch")})
    assert res.status_code == 201


def test_us02_ak4_nur_eine_vorbestellung_pro_tag(app, guest):
    guest.post("/api/preorders", json={"menu_id": menu_id(app, TODAY, "Vegi")})
    res = guest.post("/api/preorders", json={"menu_id": menu_id(app, TODAY, "Fleisch")})
    assert res.status_code == 409
    assert "bereits" in res.get_json()["error"]


def test_us02_ak5_menue_fremder_kantine_nicht_bestellbar(app, guest):
    res = guest.post("/api/preorders", json={"menu_id": menu_id(app, TODAY, "Fremdes Menü", canteen_id=2)})
    assert res.status_code == 404


def test_us02_meine_vorbestellungen(app, guest):
    guest.post("/api/preorders", json={"menu_id": menu_id(app, TODAY, "Vegi")})
    mine = guest.get("/api/preorders/mine").get_json()["preorders"]
    assert [p["menu"]["name"] for p in mine] == ["Vegi"]


# ---------------------------------------------------------------- US-03

def _order(app, guest, name="Vegi"):
    return guest.post("/api/preorders", json={"menu_id": menu_id(app, TODAY, name)}).get_json()


def test_us03_ak1_menue_wechseln_vor_bestellschluss(app, guest):
    order = _order(app, guest)
    res = guest.patch(f"/api/preorders/{order['id']}", json={"menu_id": menu_id(app, TODAY, "Fleisch")})
    assert res.status_code == 200
    assert res.get_json()["menu"]["name"] == "Fleisch"
    assert res.get_json()["pickup_code"] == order["pickup_code"]   # Code bleibt gleich


def test_us03_ak2_wechsel_nur_am_selben_tag(app, guest):
    order = _order(app, guest)
    res = guest.patch(f"/api/preorders/{order['id']}", json={"menu_id": menu_id(app, TODAY + timedelta(days=1), "Fleisch")})
    assert res.status_code == 400


def test_us03_ak3_stornieren_vor_bestellschluss(app, guest):
    order = _order(app, guest)
    assert guest.delete(f"/api/preorders/{order['id']}").status_code == 200
    assert guest.get("/api/preorders/mine").get_json()["preorders"] == []
    # nach dem Stornieren kann neu bestellt werden
    assert guest.post("/api/preorders", json={"menu_id": menu_id(app, TODAY, "Fleisch")}).status_code == 201


def test_us03_ak4_nach_bestellschluss_keine_aenderung(app, guest):
    order = _order(app, guest)
    set_time(app, "10:01")
    assert guest.delete(f"/api/preorders/{order['id']}").status_code == 409
    res = guest.patch(f"/api/preorders/{order['id']}", json={"menu_id": menu_id(app, TODAY, "Fleisch")})
    assert res.status_code == 409


def test_us03_ak5_fremde_vorbestellung_nicht_aenderbar(app, guest, guest2):
    order = _order(app, guest)
    assert guest2.delete(f"/api/preorders/{order['id']}").status_code == 404
