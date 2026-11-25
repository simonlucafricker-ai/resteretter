"""US-04: Als Gast möchte ich einen Abhol-Code (QR) erhalten, damit ich ohne Anstehen abholen kann."""
from conftest import TODAY, menu_id


def _code(app, guest):
    return guest.post("/api/preorders", json={"menu_id": menu_id(app, TODAY, "Vegi")}).get_json()["pickup_code"]


def test_ak1_jede_vorbestellung_hat_eindeutigen_code(app, guest, guest2):
    a = _code(app, guest)
    b = guest2.post("/api/preorders", json={"menu_id": menu_id(app, TODAY, "Vegi")}).get_json()["pickup_code"]
    assert a != b


def test_ak2_qr_code_als_svg(app, guest):
    res = guest.get(f"/api/codes/{_code(app, guest)}.svg")
    assert res.status_code == 200
    assert res.mimetype == "image/svg+xml"
    assert b"<svg" in res.data


def test_ak3_qr_code_nur_fuer_besitzer_und_personal(app, guest, guest2, cashier):
    code = _code(app, guest)
    assert guest2.get(f"/api/codes/{code}.svg").status_code == 404
    assert cashier.get(f"/api/codes/{code}.svg").status_code == 200
