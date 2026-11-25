"""US-11 Vorbestellungen pro Menü zum Bestellschluss, US-14 Tageserfassung produziert/ausgegeben/entsorgt."""
from flask import Blueprint, request

from . import clock, rules
from .auth import current_canteen, current_user, login_required
from .db import get_db, transaction
from .errors import ApiError

bp = Blueprint("kitchen", __name__, url_prefix="/api/kitchen")


def _day_arg():
    return clock.parse_date(request.args["day"]) if request.args.get("day") else clock.today()


def _menus_of_day(db, day: str):
    return db.execute("SELECT * FROM menu WHERE canteen_id = ? AND day = ? ORDER BY id",
                      (current_user()["canteen_id"], day)).fetchall()


def _issued_counts(db, menu_id: int) -> dict:
    """Wie viele Portionen wurden über die App ausgegeben (vorbestellt / gerettet)?"""
    pre = db.execute("SELECT COUNT(*) FROM preorder WHERE menu_id = ? AND status = 'picked_up'",
                     (menu_id,)).fetchone()[0]
    res = db.execute(
        "SELECT COUNT(*) FROM rescue_reservation r JOIN rescue_offer o ON o.id = r.offer_id "
        "WHERE o.menu_id = ? AND r.status = 'picked_up'", (menu_id,)).fetchone()[0]
    return {"preorders_picked_up": pre, "rescued_picked_up": res}


@bp.get("/summary")
@login_required("kitchen")
def summary():
    day = _day_arg()
    db = get_db()
    canteen = current_canteen()
    menus = []
    for m in _menus_of_day(db, day.isoformat()):
        ordered = db.execute(
            "SELECT COUNT(*) FROM preorder WHERE menu_id = ? AND status <> 'cancelled'", (m["id"],)).fetchone()[0]
        menus.append({"id": m["id"], "name": m["name"], "preorders": ordered, **_issued_counts(db, m["id"])})
    now = clock.now()
    return {
        "day": day.isoformat(),
        "cutoff": canteen["order_cutoff"],
        "final": not rules.ordering_open(now, day, canteen["order_cutoff"]),
        "as_of": now.strftime("%H:%M"),
        "menus": menus,
        "total_preorders": sum(m["preorders"] for m in menus),
    }


@bp.get("/tally")
@login_required("kitchen")
def get_tally():
    day = _day_arg()
    db = get_db()
    entries = []
    for m in _menus_of_day(db, day.isoformat()):
        saved = db.execute("SELECT * FROM daily_tally WHERE menu_id = ?", (m["id"],)).fetchone()
        counts = _issued_counts(db, m["id"])
        entries.append({
            "menu_id": m["id"],
            "menu_name": m["name"],
            "produced": saved["produced"] if saved else None,
            "issued": saved["issued"] if saved else None,
            "wasted": saved["wasted"] if saved else None,
            "saved": saved is not None,
            "app_issued": counts["preorders_picked_up"] + counts["rescued_picked_up"],
        })
    return {"day": day.isoformat(), "entries": entries}


def _non_negative_int(value, field: str, menu_name: str) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise ApiError(f"{menu_name}: «{field}» muss eine ganze Zahl sein.")
    if number < 0:
        raise ApiError(f"{menu_name}: «{field}» darf nicht negativ sein.")
    return number


@bp.put("/tally")
@login_required("kitchen")
def save_tally():
    data = request.get_json(silent=True) or {}
    day = clock.parse_date(data.get("day"), "Tag")
    if day > clock.today():
        raise ApiError("Die Tageserfassung ist erst am betreffenden Tag möglich.")
    db = get_db()
    menus = {m["id"]: m for m in _menus_of_day(db, day.isoformat())}
    entries = data.get("entries") or []
    if not entries:
        raise ApiError("Keine Werte übermittelt.")

    rows = []
    for e in entries:
        menu = menus.get(int(e.get("menu_id", 0)))
        if menu is None:
            raise ApiError("Unbekanntes Menü in der Erfassung.")
        produced = _non_negative_int(e.get("produced"), "Produziert", menu["name"])
        issued = _non_negative_int(e.get("issued"), "Ausgegeben", menu["name"])
        wasted = _non_negative_int(e.get("wasted"), "Entsorgt", menu["name"])
        if issued + wasted > produced:
            raise ApiError(f"{menu['name']}: Ausgegeben + Entsorgt ({issued + wasted}) "
                           f"ist grösser als Produziert ({produced}).")
        rows.append((menu["id"], menu["canteen_id"], day.isoformat(), produced, issued, wasted))

    now = clock.now().isoformat()
    with transaction(db):
        for r in rows:
            db.execute(
                "INSERT INTO daily_tally (menu_id, canteen_id, day, produced, issued, wasted, updated_by, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(menu_id) DO UPDATE SET produced = excluded.produced, issued = excluded.issued, "
                "wasted = excluded.wasted, updated_by = excluded.updated_by, updated_at = excluded.updated_at",
                (*r, current_user()["id"], now))
    return {"ok": True, "saved": len(rows)}
