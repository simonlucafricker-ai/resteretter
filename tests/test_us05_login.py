"""US-05: Als Gast möchte ich mich mit meiner Firmen-E-Mail ohne Passwort anmelden."""
from datetime import timedelta

from conftest import DOMAIN, login


def test_ak1_firmen_email_erhaelt_login_link_und_wird_gast(app):
    client = login(app, f"neu.person@{DOMAIN}")
    me = client.get("/api/auth/me").get_json()["user"]
    assert me["email"] == f"neu.person@{DOMAIN}"
    assert me["name"] == "Neu Person"
    assert me["role"] == "guest"
    assert me["canteen"]["name"] == "Test AG"


def test_ak2_fremde_domain_wird_abgelehnt(app):
    res = app.test_client().post("/api/auth/request-link", json={"email": "jemand@gmail.com"})
    assert res.status_code == 403
    assert "Firmen-E-Mail" in res.get_json()["error"]


def test_ak2_ungueltige_email(app):
    res = app.test_client().post("/api/auth/request-link", json={"email": "keine-email"})
    assert res.status_code == 400


def test_ak3_link_ist_nur_einmal_gueltig(app):
    client = app.test_client()
    link = client.post("/api/auth/request-link", json={"email": f"anna@{DOMAIN}"}).get_json()["demo_link"]
    assert "fehler" not in client.get(link).headers["Location"]
    second = app.test_client().get(link)
    assert "fehler=link" in second.headers["Location"]


def test_ak3_link_laeuft_nach_15_minuten_ab(app):
    client = app.test_client()
    link = client.post("/api/auth/request-link", json={"email": f"anna@{DOMAIN}"}).get_json()["demo_link"]
    app.config["FIXED_NOW"] += timedelta(minutes=16)
    assert "fehler=link" in client.get(link).headers["Location"]
    assert client.get("/api/auth/me").get_json()["user"] is None


def test_ak4_personal_behaelt_seine_rolle(app):
    me = login(app, f"Kueche@{DOMAIN.upper()}").get("/api/auth/me").get_json()   # Gross-/Kleinschreibung egal
    assert me["user"]["role"] == "kitchen"


def test_ak5_ohne_login_kein_zugriff(app):
    assert app.test_client().get("/api/menus").status_code == 401


def test_ak5_gast_hat_keinen_zugriff_auf_kuechenfunktionen(guest):
    assert guest.get("/api/kitchen/summary").status_code == 403
    assert guest.post("/api/menus", json={}).status_code == 403


def test_logout(guest):
    guest.post("/api/auth/logout")
    assert guest.get("/api/auth/me").get_json()["user"] is None
