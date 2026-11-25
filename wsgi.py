"""Einstiegspunkt für Webserver (z.B. PythonAnywhere, gunicorn).

Der Server importiert diese Datei und verwendet die Variable `application`.
Beim Start wird die Datenbank angelegt und – falls leer – mit Demo-Daten gefüllt.
Lokal startet man die App weiterhin mit `py run.py`.

Einstellungen über Umgebungsvariablen (siehe README):
    RR_DEMO_MODE=1        Demo-Leiste und Demo-Login-Links (Standard: an)
    RR_SECURE_COOKIES=1   Session-Cookie nur über HTTPS senden (online empfohlen)
    RR_SECRET_KEY=...     optional; sonst wird instance/secret_key automatisch erzeugt
"""
from werkzeug.middleware.proxy_fix import ProxyFix

from app import create_app
from app.clock import today
from app.db import get_db, init_db
from app.seed import ensure_demo_data

app = create_app()

with app.app_context():
    init_db()
    ensure_demo_data(get_db(), today())

# Hinter dem Proxy des Hosters: richtige Adresse (https://…) für die Login-Links verwenden
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

application = app
