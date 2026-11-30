"""Startet ResteRetter lokal.

    py run.py            # startet auf http://localhost:5000 (legt beim ersten Mal Demo-Daten an)
    py run.py --reset    # löscht die Datenbank und legt frische Demo-Daten an
    py run.py --host 0.0.0.0   # im WLAN erreichbar, z.B. für Tests mit dem Handy
    py run.py --proxy    # hinter einem HTTPS-Tunnel (z.B. Cloudflare), siehe docs/cloudflare-tunnel.md
"""
import argparse
import os

from werkzeug.middleware.proxy_fix import ProxyFix

from app import create_app
from app.clock import today
from app.db import get_db, init_db
from app.seed import ensure_demo_data


def main():
    parser = argparse.ArgumentParser(description="ResteRetter MVP starten")
    parser.add_argument("--reset", action="store_true", help="Datenbank neu aufsetzen")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--proxy", action="store_true",
                        help="hinter einem HTTPS-Tunnel/Proxy: öffentliche Adresse für Login-Links übernehmen")
    args = parser.parse_args()

    app = create_app()
    db_path = app.config["DATABASE"]
    if args.reset and os.path.exists(db_path):
        os.remove(db_path)

    with app.app_context():
        init_db()
        if ensure_demo_data(get_db(), today()):
            print("Demo-Daten angelegt.")

    if args.proxy:
        # Der Tunnel meldet die öffentliche https-Adresse in X-Forwarded-*-Headern
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
        print("Proxy-Modus: Login-Links verwenden die öffentliche Adresse des Tunnels.")

    print(f"ResteRetter läuft auf http://{'localhost' if args.host == '127.0.0.1' else args.host}:{args.port}")
    app.run(host=args.host, port=args.port, debug=False)


if __name__ == "__main__":
    main()
