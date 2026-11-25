"""Nur im Demo-Modus: Uhr verstellen und Demo-Daten zurücksetzen (für Sprint-Reviews).

Damit lässt sich in einer 10-minütigen Demo der ganze Tagesablauf zeigen:
09:55 vorbestellen -> 10:05 Bestellschluss -> 13:35 Reste freigeben -> retten -> Kasse.
"""
from datetime import datetime

from flask import Blueprint, current_app, request, session

from . import clock
from .db import get_db, init_db
from .errors import ApiError
from .seed import seed_demo

bp = Blueprint("demo", __name__, url_prefix="/api/demo")


@bp.get("/clock")
def get_clock():
    return {"now": clock.now().isoformat(), "offset_s": clock.demo_offset_s()}


@bp.post("/clock")
def set_clock():
    """{"time": "HH:MM"} stellt die Demo-Uhr auf heute HH:MM, {"reset": true} zurück auf Echtzeit."""
    data = request.get_json(silent=True) or {}
    if data.get("reset"):
        clock.set_demo_offset_s(0)
    else:
        target_time = clock.parse_hhmm(data.get("time"))
        real_now = clock.real_now()
        target = datetime.combine(real_now.date(), target_time)
        clock.set_demo_offset_s((target - real_now).total_seconds())
    return get_clock()


@bp.post("/reset")
def reset_data():
    if current_app.config.get("TESTING"):
        raise ApiError("Im Testmodus nicht verfügbar.", 400)
    db = get_db()
    tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type = 'table' "
                                       "AND name NOT LIKE 'sqlite_%'")]
    db.execute("PRAGMA foreign_keys = OFF")
    for t in tables:
        db.execute(f"DROP TABLE IF EXISTS {t}")
    db.execute("PRAGMA foreign_keys = ON")
    init_db()   # legt auch die Tabelle `setting` neu an -> Demo-Uhr wieder auf Echtzeit
    seed_demo(db, clock.today())
    session.clear()
    return {"ok": True}
