"""US-02 Menü vorbestellen, US-03 ändern/stornieren bis Bestellschluss, US-04 Abhol-Code."""
import sqlite3

from flask import Blueprint, request

from . import clock, rules
from .auth import current_canteen, current_user, login_required
from .codes import unique_code
from .db import get_db, transaction
from .errors import ApiError, not_found
from .menus import load_menu, menu_to_dict

bp = Blueprint("preorders", __name__, url_prefix="/api")


def _ensure_ordering_open(day: str, action: str):
    canteen = current_canteen()
    if not rules.ordering_open(clock.now(), clock.parse_date(day), canteen["order_cutoff"]):
        raise ApiError(f"Bestellschluss ({canteen['order_cutoff']} Uhr) ist vorbei – "
                       f"{action} ist für diesen Tag nicht mehr möglich.", 409)


def preorder_to_dict(row) -> dict:
    menu = get_db().execute("SELECT * FROM menu WHERE id = ?", (row["menu_id"],)).fetchone()
    return {
        "id": row["id"],
        "day": row["day"],
        "status": row["status"],
        "pickup_code": row["pickup_code"],
        "picked_up_at": row["picked_up_at"],
        "menu": menu_to_dict(menu),
    }


def _load_own(preorder_id: int):
    row = get_db().execute("SELECT * FROM preorder WHERE id = ? AND user_id = ?",
                           (preorder_id, current_user()["id"])).fetchone()
    if row is None:
        raise not_found("Vorbestellung")
    return row


@bp.get("/preorders/mine")
@login_required("guest")
def my_preorders():
    """Alle nicht stornierten Vorbestellungen ab heute (bzw. ab ?from=)."""
    since = request.args.get("from") or clock.today().isoformat()
    rows = get_db().execute(
        "SELECT * FROM preorder WHERE user_id = ? AND day >= ? AND status <> 'cancelled' ORDER BY day",
        (current_user()["id"], clock.parse_date(since).isoformat())).fetchall()
    return {"preorders": [preorder_to_dict(r) for r in rows]}


@bp.post("/preorders")
@login_required("guest")
def create_preorder():
    menu = load_menu(int((request.get_json(silent=True) or {}).get("menu_id", 0)))
    _ensure_ordering_open(menu["day"], "Vorbestellen")
    db = get_db()
    user_id = current_user()["id"]
    now = clock.now().isoformat()
    try:
        with transaction(db):
            cur = db.execute(
                "INSERT INTO preorder (user_id, menu_id, day, status, pickup_code, created_at, updated_at) "
                "VALUES (?, ?, ?, 'active', ?, ?, ?)",
                (user_id, menu["id"], menu["day"], unique_code(db, rules.PREFIX_PREORDER), now, now))
    except sqlite3.IntegrityError:
        # uq_preorder_user_day: höchstens eine Vorbestellung pro Tag
        raise ApiError("Du hast für diesen Tag bereits ein Menü vorbestellt. "
                       "Du kannst die bestehende Bestellung ändern.", 409)
    return preorder_to_dict(_load_own(cur.lastrowid)), 201


@bp.patch("/preorders/<int:preorder_id>")
@login_required("guest")
def change_preorder(preorder_id):
    order = _load_own(preorder_id)
    if order["status"] != "active":
        raise ApiError("Diese Vorbestellung kann nicht mehr geändert werden.", 409)
    _ensure_ordering_open(order["day"], "Ändern")
    menu = load_menu(int((request.get_json(silent=True) or {}).get("menu_id", 0)))
    if menu["day"] != order["day"]:
        raise ApiError("Du kannst nur zu einem Menü am selben Tag wechseln.")
    db = get_db()
    with transaction(db):
        db.execute("UPDATE preorder SET menu_id = ?, updated_at = ? WHERE id = ?",
                   (menu["id"], clock.now().isoformat(), preorder_id))
    return preorder_to_dict(_load_own(preorder_id))


@bp.delete("/preorders/<int:preorder_id>")
@login_required("guest")
def cancel_preorder(preorder_id):
    order = _load_own(preorder_id)
    if order["status"] != "active":
        raise ApiError("Diese Vorbestellung kann nicht mehr storniert werden.", 409)
    _ensure_ordering_open(order["day"], "Stornieren")
    db = get_db()
    with transaction(db):
        db.execute("UPDATE preorder SET status = 'cancelled', updated_at = ? WHERE id = ?",
                   (clock.now().isoformat(), preorder_id))
    return {"ok": True}
