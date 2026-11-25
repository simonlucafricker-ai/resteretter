"""Betrieb auf einem Webserver: Zeitzone, gemeinsame Demo-Uhr, Session-Schlüssel, Start über wsgi.py."""
import importlib
import sys
from datetime import date

from app import _load_or_create_secret_key, create_app
from app import clock
from app.db import get_db, init_db
from app.seed import ensure_demo_data


def _app(tmp_path, **extra):
    app = create_app({"TESTING": True, "SECRET_KEY": "x", "DEMO_MODE": True,
                      "DATABASE": str(tmp_path / "srv.sqlite"), **extra})
    with app.app_context():
        init_db()
    return app


def test_uhr_rechnet_in_schweizer_zeit_auch_auf_utc_servern(tmp_path):
    zurich, utc = _app(tmp_path), _app(tmp_path, TIMEZONE="UTC")
    with zurich.app_context():
        t_zh = clock.real_now()
    with utc.app_context():
        t_utc = clock.real_now()
    diff = round((t_zh - t_utc).total_seconds() / 3600)
    assert diff in (1, 2)   # Winterzeit +1 h, Sommerzeit +2 h


def test_demo_uhr_gilt_fuer_alle_server_prozesse(tmp_path):
    prozess_a, prozess_b = _app(tmp_path), _app(tmp_path)   # zwei Worker, dieselbe Datenbank
    res = prozess_a.test_client().post("/api/demo/clock", json={"time": "09:55"})
    assert res.get_json()["now"][11:16] == "09:55"
    assert prozess_b.test_client().get("/api/demo/clock").get_json()["now"][11:16] == "09:55"
    prozess_b.test_client().post("/api/demo/clock", json={"reset": True})
    assert prozess_a.test_client().get("/api/demo/clock").get_json()["offset_s"] == 0


def test_ohne_demo_modus_kein_versatz(tmp_path):
    app = _app(tmp_path, DEMO_MODE=False)
    with app.app_context():
        assert clock.demo_offset_s() == 0
    assert app.test_client().post("/api/demo/clock", json={"time": "09:55"}).status_code == 404


def test_session_schluessel_wird_einmal_erzeugt_und_wiederverwendet(tmp_path):
    first = _load_or_create_secret_key(str(tmp_path))
    assert len(first) == 64
    assert _load_or_create_secret_key(str(tmp_path)) == first


def test_demo_daten_werden_nur_einmal_angelegt(tmp_path):
    app = _app(tmp_path)
    with app.app_context():
        assert ensure_demo_data(get_db(), date(2026, 11, 24)) is True
        assert ensure_demo_data(get_db(), date(2026, 11, 24)) is False
        assert get_db().execute("SELECT COUNT(*) FROM canteen").fetchone()[0] == 1


def test_wsgi_startet_app_mit_demo_daten(tmp_path, monkeypatch):
    monkeypatch.setenv("RR_DATABASE", str(tmp_path / "wsgi.sqlite"))
    monkeypatch.setenv("RR_SECRET_KEY", "x")
    sys.modules.pop("wsgi", None)
    wsgi = importlib.import_module("wsgi")
    client = wsgi.application.test_client()   # läuft durch ProxyFix wie auf dem Server
    assert client.get("/").status_code == 200
    res = client.post("/api/auth/request-link", json={"email": "kueche@muster-ag.ch"},
                      headers={"X-Forwarded-Proto": "https", "X-Forwarded-Host": "gruppe7.example.org"})
    assert res.status_code == 200
    assert res.get_json()["demo_link"].startswith("https://gruppe7.example.org/auth/verify")
