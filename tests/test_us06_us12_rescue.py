"""US-12: Küchenpersonal gibt Restportionen frei. US-06: Gast reserviert Restportionen günstiger."""
from datetime import timedelta

from conftest import TODAY, menu_id, set_time

OFFER = {"portions": 2, "discount_pct": 50, "pickup_from": "13:30", "pickup_until": "15:00"}


def _release(app, kitchen, name="Fleisch", **overrides):
    return kitchen.post("/api/rescue-offers", json={"menu_id": menu_id(app, TODAY, name), **OFFER, **overrides})


# ---------------------------------------------------------------- US-12

def test_us12_ak1_freigabe_mit_anzahl_rabatt_abholzeit(app, kitchen):
    set_time(app, "13:30")
    res = _release(app, kitchen)
    assert res.status_code == 201
    offer = res.get_json()
    assert offer["portions"] == 2 and offer["available"] == 2
    assert offer["price_cents"] == 730            # 50 % von 14.50, gerundet auf 10 Rp.
    assert (offer["pickup_from"], offer["pickup_until"]) == ("13:30", "15:00")


def test_us12_ak2_nur_menues_von_heute(app, kitchen):
    res = kitchen.post("/api/rescue-offers", json={"menu_id": menu_id(app, TODAY + timedelta(days=1), "Fleisch"), **OFFER})
    assert res.status_code == 400


def test_us12_ak3_ungueltige_eingaben(app, kitchen):
    assert _release(app, kitchen, portions=0).status_code == 400
    assert _release(app, kitchen, discount_pct=95).status_code == 400
    assert _release(app, kitchen, pickup_until="13:00").status_code == 400
    set_time(app, "15:30")
    assert _release(app, kitchen).status_code == 400      # Abholzeit schon vorbei


def test_us12_ak4_ein_angebot_pro_menue(app, kitchen):
    _release(app, kitchen)
    assert _release(app, kitchen).status_code == 409


def test_us12_ak5_anzahl_korrigieren_nicht_unter_reserviert(app, kitchen, guest):
    offer = _release(app, kitchen).get_json()
    guest.post(f"/api/rescue-offers/{offer['id']}/reserve")
    assert kitchen.patch(f"/api/rescue-offers/{offer['id']}", json={"portions": 0}).status_code == 409
    res = kitchen.patch(f"/api/rescue-offers/{offer['id']}", json={"portions": 5})
    assert res.get_json()["available"] == 4


def test_us12_nur_kueche_darf_freigeben(app, guest):
    assert guest.post("/api/rescue-offers", json={"menu_id": menu_id(app, TODAY, "Fleisch"), **OFFER}).status_code == 403


# ---------------------------------------------------------------- US-06

def test_us06_ak1_gast_sieht_und_reserviert_restportion(app, kitchen, guest):
    offer = _release(app, kitchen).get_json()
    listed = guest.get("/api/rescue-offers").get_json()["offers"]
    assert listed[0]["id"] == offer["id"] and listed[0]["price_cents"] == 730
    res = guest.post(f"/api/rescue-offers/{offer['id']}/reserve")
    assert res.status_code == 201
    assert res.get_json()["pickup_code"].startswith("R-")
    assert res.get_json()["offer"]["available"] == 1


def test_us06_ak2_keine_ueberbuchung(app, kitchen, guest, guest2):
    offer = _release(app, kitchen, portions=1).get_json()
    assert guest.post(f"/api/rescue-offers/{offer['id']}/reserve").status_code == 201
    res = guest2.post(f"/api/rescue-offers/{offer['id']}/reserve")
    assert res.status_code == 409
    assert "vergriffen" in res.get_json()["error"]


def test_us06_ak3_eine_portion_pro_gast_und_angebot(app, kitchen, guest):
    offer = _release(app, kitchen).get_json()
    guest.post(f"/api/rescue-offers/{offer['id']}/reserve")
    assert guest.post(f"/api/rescue-offers/{offer['id']}/reserve").status_code == 409


def test_us06_ak4_nach_abholzeit_nicht_mehr_reservierbar(app, kitchen, guest):
    offer = _release(app, kitchen).get_json()
    set_time(app, "15:00")
    assert guest.post(f"/api/rescue-offers/{offer['id']}/reserve").status_code == 409


def test_us06_ak5_stornieren_gibt_portion_frei(app, kitchen, guest, guest2):
    offer = _release(app, kitchen, portions=1).get_json()
    reservation = guest.post(f"/api/rescue-offers/{offer['id']}/reserve").get_json()
    assert guest.delete(f"/api/rescue-reservations/{reservation['id']}").status_code == 200
    assert guest2.post(f"/api/rescue-offers/{offer['id']}/reserve").status_code == 201


def test_us06_meine_reservationen(app, kitchen, guest):
    offer = _release(app, kitchen).get_json()
    guest.post(f"/api/rescue-offers/{offer['id']}/reserve")
    mine = guest.get("/api/rescue-reservations/mine").get_json()["reservations"]
    assert len(mine) == 1 and mine[0]["offer"]["menu"]["name"] == "Fleisch"
