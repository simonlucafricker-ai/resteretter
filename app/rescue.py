"""US-12 Restportionen freigeben (Küche), US-06 Restportionen günstiger reservieren (Gast)."""
import sqlite3

from flask import Blueprint, request

from . import clock, rules
from .auth import current_user, login_required
from .codes import unique_code
from .db import get_db, transaction
from .errors import ApiError, not_found
from .menus import load_menu

bp = Blueprint("rescue", __name__, url_prefix="/api")

MAX_PORTIONS = 500


def _reserved_count(db, offer_id: int) -> int:
    return db.execute(
        "SELECT COUNT(*) FROM rescue_reservation WHERE offer_id = ? AND status <> 'cancelled'",
        (offer_id,)).fetchone()[0]


def _load_offer(db, offer_id: int):
    row = db.execute("SELECT * FROM rescue_offer WHERE id = ? AND canteen_id = ?",
                     (offer_id, current_user()["canteen_id"])).fetchone()
    if row is None:
        raise not_found("Angebot")
    return row


def _is_open(offer) -> bool:
    now = clock.now()
    return offer["day"] == now.date().isoformat() and now.strftime("%H:%M") < offer["pickup_until"]


def offer_to_dict(db, offer) -> dict:
    menu = db.execute("SELECT * FROM menu WHERE id = ?", (offer["menu_id"],)).fetchone()
    reserved = _reserved_count(db, offer["id"])
    mine = db.execute(
        "SELECT id, pickup_code, status FROM rescue_reservation "
        "WHERE offer_id = ? AND user_id = ? AND status <> 'cancelled'",
        (offer["id"], current_user()["id"])).fetchone()
    return {
        "id": offer["id"],
        "day": offer["day"],
        "menu": {"id": menu["id"], "name": menu["name"], "description": menu["description"],
                 "price_cents": menu["price_cents"]},
        "portions": offer["portions"],
        "reserved": reserved,
        "available": max(offer["portions"] - reserved, 0),
        "discount_pct": offer["discount_pct"],
        "price_cents": offer["price_cents"],
        "pickup_from": offer["pickup_from"],
        "pickup_until": offer["pickup_until"],
        "open": _is_open(offer),
        "my_reservation": dict(mine) if mine else None,
    }


def _parse_int(value, field: str, lo: int, hi: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise ApiError(f"{field} muss eine ganze Zahl sein.")
    if not lo <= number <= hi:
        raise ApiError(f"{field} muss zwischen {lo} und {hi} liegen.")
    return number


# ---------------------------------------------------------------- Küche (US-12)

@bp.post("/rescue-offers")
@login_required("kitchen")
def create_offer():
    data = request.get_json(silent=True) or {}
    menu = load_menu(int(data.get("menu_id", 0)))
    now = clock.now()
    if menu["day"] != now.date().isoformat():
        raise ApiError("Restportionen können nur für Menüs von heute freigegeben werden.")
    portions = _parse_int(data.get("portions"), "Anzahl Portionen", 1, MAX_PORTIONS)
    discount = _parse_int(data.get("discount_pct"), "Rabatt (%)", 1, 90)
    pickup_from = clock.parse_hhmm(data.get("pickup_from"), "Abholzeit von").strftime("%H:%M")
    pickup_until = clock.parse_hhmm(data.get("pickup_until"), "Abholzeit bis").strftime("%H:%M")
    if pickup_until <= pickup_from:
        raise ApiError("Das Ende der Abholzeit muss nach dem Beginn liegen.")
    if pickup_until <= now.strftime("%H:%M"):
        raise ApiError("Das Ende der Abholzeit liegt bereits in der Vergangenheit.")

    db = get_db()
    try:
        with transaction(db):
            cur = db.execute(
                "INSERT INTO rescue_offer (canteen_id, menu_id, day, portions, discount_pct, price_cents, "
                "pickup_from, pickup_until, created_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (menu["canteen_id"], menu["id"], menu["day"], portions, discount,
                 rules.rescue_price_cents(menu["price_cents"], discount),
                 pickup_from, pickup_until, current_user()["id"], now.isoformat()))
    except sqlite3.IntegrityError:
        raise ApiError("Für dieses Menü wurden bereits Restportionen freigegeben – passe dort die Anzahl an.", 409)
    return offer_to_dict(db, _load_offer(db, cur.lastrowid)), 201


@bp.patch("/rescue-offers/<int:offer_id>")
@login_required("kitchen")
def update_offer(offer_id):
    """Anzahl korrigieren, z.B. wenn weniger übrig ist als gedacht. 0 = Angebot schliessen."""
    db = get_db()
    data = request.get_json(silent=True) or {}
    with transaction(db):
        offer = _load_offer(db, offer_id)
        portions = _parse_int(data.get("portions"), "Anzahl Portionen", 0, MAX_PORTIONS)
        reserved = _reserved_count(db, offer_id)
        if portions < reserved:
            raise ApiError(f"Es sind bereits {reserved} Portionen reserviert – weniger geht nicht.", 409)
        db.execute("UPDATE rescue_offer SET portions = ? WHERE id = ?", (portions, offer["id"]))
    return offer_to_dict(db, _load_offer(db, offer_id))


# ---------------------------------------------------------------- Gäste & Küche: Übersicht

@bp.get("/rescue-offers")
@login_required()
def list_offers():
    day = clock.parse_date(request.args["day"]) if request.args.get("day") else clock.today()
    db = get_db()
    rows = db.execute("SELECT * FROM rescue_offer WHERE canteen_id = ? AND day = ? ORDER BY id",
                      (current_user()["canteen_id"], day.isoformat())).fetchall()
    return {"day": day.isoformat(), "offers": [offer_to_dict(db, r) for r in rows]}


# ---------------------------------------------------------------- Gast (US-06)

@bp.post("/rescue-offers/<int:offer_id>/reserve")
@login_required("guest")
def reserve(offer_id):
    db = get_db()
    user_id = current_user()["id"]
    try:
        # BEGIN IMMEDIATE: Prüfen und Einfügen passieren atomar -> keine Überbuchung
        with transaction(db):
            offer = _load_offer(db, offer_id)
            if not _is_open(offer):
                raise ApiError("Die Abholzeit für dieses Angebot ist vorbei.", 409)
            if _reserved_count(db, offer_id) >= offer["portions"]:
                raise ApiError("Leider schon vergriffen – alle Portionen sind reserviert.", 409)
            cur = db.execute(
                "INSERT INTO rescue_reservation (offer_id, user_id, status, pickup_code, created_at) "
                "VALUES (?, ?, 'active', ?, ?)",
                (offer_id, user_id, unique_code(db, rules.PREFIX_RESCUE), clock.now().isoformat()))
    except sqlite3.IntegrityError:
        raise ApiError("Du hast für dieses Angebot bereits eine Portion reserviert.", 409)
    row = db.execute("SELECT * FROM rescue_reservation WHERE id = ?", (cur.lastrowid,)).fetchone()
    return {"id": row["id"], "pickup_code": row["pickup_code"], "status": row["status"],
            "offer": offer_to_dict(db, offer)}, 201


@bp.get("/rescue-reservations/mine")
@login_required("guest")
def my_reservations():
    db = get_db()
    rows = db.execute(
        "SELECT r.*, o.day FROM rescue_reservation r JOIN rescue_offer o ON o.id = r.offer_id "
        "WHERE r.user_id = ? AND o.day >= ? AND r.status <> 'cancelled' ORDER BY r.id",
        (current_user()["id"], clock.today().isoformat())).fetchall()
    result = []
    for r in rows:
        offer = db.execute("SELECT * FROM rescue_offer WHERE id = ?", (r["offer_id"],)).fetchone()
        result.append({"id": r["id"], "pickup_code": r["pickup_code"], "status": r["status"],
                       "picked_up_at": r["picked_up_at"], "offer": offer_to_dict(db, offer)})
    return {"reservations": result}


@bp.delete("/rescue-reservations/<int:reservation_id>")
@login_required("guest")
def cancel_reservation(reservation_id):
    db = get_db()
    with transaction(db):
        row = db.execute("SELECT * FROM rescue_reservation WHERE id = ? AND user_id = ?",
                         (reservation_id, current_user()["id"])).fetchone()
        if row is None:
            raise not_found("Reservation")
        if row["status"] != "active":
            raise ApiError("Diese Reservation kann nicht mehr storniert werden.", 409)
        db.execute("UPDATE rescue_reservation SET status = 'cancelled' WHERE id = ?", (reservation_id,))
    return {"ok": True}
