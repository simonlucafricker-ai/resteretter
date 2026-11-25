"""US-13: Als Kassenpersonal möchte ich Abhol-Codes scannen und abhaken."""
from datetime import timedelta

from conftest import TODAY, menu_id, set_time


def _code(app, guest, day=TODAY):
    return guest.post("/api/preorders", json={"menu_id": menu_id(app, day, "Vegi")}).get_json()["pickup_code"]


def test_ak1_code_pruefen_zeigt_menue_gast_und_preis(app, guest, cashier):
    code = _code(app, guest)
    set_time(app, "12:00")
    r = cashier.get(f"/api/pickup/{code}").get_json()
    assert r["valid"] is True
    assert (r["menu_name"], r["guest_name"], r["price_cents"]) == ("Vegi", "Anna", 1290)


def test_ak2_ausgabe_bestaetigen_und_doppelte_ausgabe_verhindern(app, guest, cashier):
    code = _code(app, guest)
    set_time(app, "12:00")
    assert cashier.post(f"/api/pickup/{code}/confirm").get_json()["status"] == "picked_up"
    again = cashier.post(f"/api/pickup/{code}/confirm")
    assert again.status_code == 409
    assert "Bereits abgeholt um 12:00" in again.get_json()["error"]


def test_ak3_stornierte_und_falsche_tage_werden_abgelehnt(app, guest, guest2, cashier):
    order = guest.post("/api/preorders", json={"menu_id": menu_id(app, TODAY, "Vegi")}).get_json()
    guest.delete(f"/api/preorders/{order['id']}")
    assert cashier.post(f"/api/pickup/{order['pickup_code']}/confirm").status_code == 409

    tomorrow_code = _code(app, guest2, TODAY + timedelta(days=1))
    r = cashier.get(f"/api/pickup/{tomorrow_code}").get_json()
    assert r["valid"] is False and "nicht für heute" in r["problems"][0]


def test_ak4_unbekannter_code(cashier):
    assert cashier.get("/api/pickup/V-ZZZZZZ").status_code == 404


def test_ak5_eingabe_ohne_bindestrich_und_klein(app, guest, cashier):
    code = _code(app, guest)
    assert cashier.get(f"/api/pickup/{code.replace('-', '').lower()}").get_json()["code"] == code


def test_ak6_rettungscode_mit_hinweis_ausserhalb_abholzeit(app, kitchen, guest, cashier):
    offer = kitchen.post("/api/rescue-offers", json={"menu_id": menu_id(app, TODAY, "Fleisch"), "portions": 3,
                                                     "discount_pct": 50, "pickup_from": "13:30", "pickup_until": "15:00"}).get_json()
    code = guest.post(f"/api/rescue-offers/{offer['id']}/reserve").get_json()["pickup_code"]
    r = cashier.get(f"/api/pickup/{code}").get_json()
    assert r["valid"] is True and r["price_cents"] == 730
    assert r["warnings"]                     # 09:00 liegt vor der Abholzeit
    set_time(app, "14:00")
    assert cashier.get(f"/api/pickup/{code}").get_json()["warnings"] == []


def test_ak7_codes_fremder_kantine_unbekannt(app, guest):
    from conftest import login
    code = _code(app, guest)
    other = login(app, "kueche@andere.ch")
    assert other.get(f"/api/pickup/{code}").status_code == 404


def test_gast_darf_nicht_abhaken(app, guest):
    code = _code(app, guest)
    assert guest.post(f"/api/pickup/{code}/confirm").status_code == 403
