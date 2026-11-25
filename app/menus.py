"""US-01 Wochen-Menüplan ansehen, US-10 Menüs erfassen und aus der Vorwoche kopieren."""
from datetime import timedelta

from flask import Blueprint, request

from . import allergens, clock, rules
from .auth import current_canteen, current_user, login_required
from .db import get_db, transaction
from .errors import ApiError, not_found

bp = Blueprint("menus", __name__, url_prefix="/api")

WORKDAYS = 5   # Mo–Fr


def menu_to_dict(row) -> dict:
    return {
        "id": row["id"],
        "day": row["day"],
        "name": row["name"],
        "description": row["description"],
        "price_cents": row["price_cents"],
        "allergens": allergens.to_list(row["allergens"]),
    }


def load_menu(menu_id: int):
    """Menü der eigenen Kantine laden – fremde Menüs sind 'nicht gefunden'."""
    row = get_db().execute("SELECT * FROM menu WHERE id = ? AND canteen_id = ?",
                           (menu_id, current_user()["canteen_id"])).fetchone()
    if row is None:
        raise not_found("Menü")
    return row


def _parse_menu(data: dict) -> dict:
    name = str(data.get("name", "")).strip()
    if not name:
        raise ApiError("Bitte einen Menünamen angeben.")
    if len(name) > 80:
        raise ApiError("Der Menüname darf höchstens 80 Zeichen lang sein.")
    try:
        price_cents = round(float(data.get("price_chf")) * 100)
    except (TypeError, ValueError):
        raise ApiError("Bitte einen gültigen Preis in CHF angeben.")
    if not 0 <= price_cents <= 10000:
        raise ApiError("Der Preis muss zwischen CHF 0 und CHF 100 liegen.")
    codes = data.get("allergens") or []
    unknown = [c for c in codes if c not in allergens.ALLERGENS]
    if unknown:
        raise ApiError(f"Unbekannte Allergene: {', '.join(unknown)}")
    day = clock.parse_date(data.get("day"), "Tag")
    if day < clock.today():
        raise ApiError("Menüs können nicht für vergangene Tage erfasst werden.")
    if day.weekday() >= WORKDAYS:
        raise ApiError("Menüs können nur für Montag bis Freitag erfasst werden.")
    return {
        "day": day.isoformat(),
        "name": name,
        "description": str(data.get("description", "")).strip()[:300],
        "price_cents": price_cents,
        "allergens": allergens.to_stored(codes),
    }


@bp.get("/meta")
def meta():
    return {"allergens": allergens.ALLERGENS}


@bp.get("/menus")
@login_required()
def week_plan():
    ref = clock.parse_date(request.args["week"], "Woche") if request.args.get("week") else clock.today()
    start = clock.week_start(ref)
    end = start + timedelta(days=WORKDAYS - 1)
    canteen = current_canteen()
    rows = get_db().execute(
        "SELECT * FROM menu WHERE canteen_id = ? AND day BETWEEN ? AND ? ORDER BY day, id",
        (canteen["id"], start.isoformat(), end.isoformat())).fetchall()

    now = clock.now()
    days = []
    for i in range(WORKDAYS):
        d = start + timedelta(days=i)
        days.append({
            "date": d.isoformat(),
            "cutoff": rules.cutoff_datetime(d, canteen["order_cutoff"]).isoformat(),
            "ordering_open": rules.ordering_open(now, d, canteen["order_cutoff"]),
            "menus": [menu_to_dict(r) for r in rows if r["day"] == d.isoformat()],
        })
    return {
        "week_start": start.isoformat(),
        "iso_week": start.isocalendar().week,
        "prev_week": (start - timedelta(days=7)).isoformat(),
        "next_week": (start + timedelta(days=7)).isoformat(),
        "today": now.date().isoformat(),
        "days": days,
    }


@bp.post("/menus")
@login_required("kitchen")
def create_menu():
    m = _parse_menu(request.get_json(silent=True) or {})
    db = get_db()
    with transaction(db):
        cur = db.execute(
            "INSERT INTO menu (canteen_id, day, name, description, price_cents, allergens, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (current_user()["canteen_id"], m["day"], m["name"], m["description"],
             m["price_cents"], m["allergens"], clock.now().isoformat()))
    return menu_to_dict(load_menu(cur.lastrowid)), 201


def _has_bookings(db, menu_id: int) -> bool:
    return db.execute(
        "SELECT EXISTS (SELECT 1 FROM preorder WHERE menu_id = ? AND status <> 'cancelled') "
        "OR EXISTS (SELECT 1 FROM rescue_offer WHERE menu_id = ?)", (menu_id, menu_id)).fetchone()[0]


@bp.put("/menus/<int:menu_id>")
@login_required("kitchen")
def update_menu(menu_id):
    existing = load_menu(menu_id)
    m = _parse_menu(request.get_json(silent=True) or {})
    db = get_db()
    if m["day"] != existing["day"] and _has_bookings(db, menu_id):
        raise ApiError("Für dieses Menü gibt es bereits Bestellungen – der Tag kann nicht mehr geändert werden.", 409)
    with transaction(db):
        db.execute("UPDATE menu SET day = ?, name = ?, description = ?, price_cents = ?, allergens = ? WHERE id = ?",
                   (m["day"], m["name"], m["description"], m["price_cents"], m["allergens"], menu_id))
    return menu_to_dict(load_menu(menu_id))


@bp.delete("/menus/<int:menu_id>")
@login_required("kitchen")
def delete_menu(menu_id):
    load_menu(menu_id)
    db = get_db()
    if _has_bookings(db, menu_id):
        raise ApiError("Für dieses Menü gibt es bereits Bestellungen – es kann nicht gelöscht werden.", 409)
    with transaction(db):
        db.execute("DELETE FROM daily_tally WHERE menu_id = ?", (menu_id,))
        db.execute("DELETE FROM menu WHERE id = ?", (menu_id,))
    return {"ok": True}


@bp.post("/menus/copy-week")
@login_required("kitchen")
def copy_week():
    data = request.get_json(silent=True) or {}
    source = clock.week_start(clock.parse_date(data.get("source_week"), "Quellwoche"))
    target = clock.week_start(clock.parse_date(data.get("target_week"), "Zielwoche"))
    if source == target:
        raise ApiError("Quell- und Zielwoche müssen verschieden sein.")
    delta = target - source
    canteen_id = current_user()["canteen_id"]
    today = clock.today()
    db = get_db()
    source_menus = db.execute(
        "SELECT * FROM menu WHERE canteen_id = ? AND day BETWEEN ? AND ? ORDER BY day, id",
        (canteen_id, source.isoformat(), (source + timedelta(days=WORKDAYS - 1)).isoformat())).fetchall()

    copied = skipped = 0
    with transaction(db):
        for row in source_menus:
            new_day = clock.parse_date(row["day"]) + delta
            duplicate = db.execute("SELECT 1 FROM menu WHERE canteen_id = ? AND day = ? AND name = ?",
                                   (canteen_id, new_day.isoformat(), row["name"])).fetchone()
            if new_day < today or duplicate:
                skipped += 1
                continue
            db.execute(
                "INSERT INTO menu (canteen_id, day, name, description, price_cents, allergens, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (canteen_id, new_day.isoformat(), row["name"], row["description"],
                 row["price_cents"], row["allergens"], clock.now().isoformat()))
            copied += 1
    return {"copied": copied, "skipped": skipped}
