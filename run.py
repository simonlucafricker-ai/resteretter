"""Startet ResteRetter lokal.

    py run.py            # startet auf http://localhost:5000 (legt beim ersten Mal Demo-Daten an)
    py run.py --reset    # löscht die Datenbank und legt frische Demo-Daten an
    py run.py --host 0.0.0.0   # im WLAN erreichbar, z.B. für Tests mit dem Handy
"""
import argparse
import os

from app import create_app
from app.clock import today
from app.db import get_db, init_db
from app.seed import ensure_demo_data


def main():
    parser = argparse.ArgumentParser(description="ResteRetter MVP starten")
    parser.add_argument("--reset", action="store_true", help="Datenbank neu aufsetzen")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()

    app = create_app()
    db_path = app.config["DATABASE"]
    if args.reset and os.path.exists(db_path):
        os.remove(db_path)

    with app.app_context():
        init_db()
        if ensure_demo_data(get_db(), today()):
            print("Demo-Daten angelegt.")

    print(f"ResteRetter läuft auf http://{'localhost' if args.host == '127.0.0.1' else args.host}:{args.port}")
    app.run(host=args.host, port=args.port, debug=False)


if __name__ == "__main__":
    main()
