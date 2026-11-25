"""Abhol-Codes: Erzeugung, QR-Grafik (US-04) und Prüfung/Abhaken an der Kasse (US-13).

Codes beginnen mit V- (Vorbestellung) oder R- (gerettete Portion).
"""
import io
from datetime import datetime

import segno
from flask import Blueprint, Response

from . import clock, rules
from .auth import current_user, login_required
from .db import get_db, transaction
from .errors import ApiError, not_found

bp = Blueprint("codes", __name__, url_prefix="/api")

STAFF_ROLES = ("cashier", "kitchen")


def unique_code(db, prefix: str) -> str:
    while True:
        code = rules.new_pickup_code(prefix)
        taken = db.execute(
            "SELECT 1 FROM preorder WHERE pickup_code = ? UNION SELECT 1 FROM rescue_reservation WHERE pickup_code = ?",
            (code, code)).fetchone()
        if not taken:
            return code


def _find(db, code: str):
    """Liefert (Art, Datensatz) oder (None, None). Verknüpft Menü, Gast und Kantine."""
    if code.startswith(rules.PREFIX_PREORDER + "-"):
        row = db.execute(
            "SELECT p.id, p.user_id, p.status, p.day, p.picked_up_at, p.pickup_code, "
            "       m.name AS menu_name, m.price_cents, m.canteen_id, "
            "       u.name AS guest_name, u.email AS guest_email, "
            "       NULL AS pickup_from, NULL AS pickup_until "
            "FROM preorder p JOIN menu m ON m.id = p.menu_id JOIN user u ON u.id = p.user_id "
            "WHERE p.pickup_code = ?", (code,)).fetchone()
        return ("preorder", row) if row else (None, None)
    if code.startswith(rules.PREFIX_RESCUE + "-"):
        row = db.execute(
            "SELECT r.id, r.user_id, r.status, o.day, r.picked_up_at, r.pickup_code, "
            "       m.name AS menu_name, o.price_cents, o.canteen_id, "
            "       u.name AS guest_name, u.email AS guest_email, "
            "       o.pickup_from, o.pickup_until "
            "FROM rescue_reservation r JOIN rescue_offer o ON o.id = r.offer_id "
            "JOIN menu m ON m.id = o.menu_id JOIN user u ON u.id = r.user_id "
            "WHERE r.pickup_code = ?", (code,)).fetchone()
        return ("rescue", row) if row else (None, None)
    return None, None


def _evaluate(kind: str, row) -> dict:
    """Prüft, ob die Ausgabe jetzt zulässig ist. problems = blockierend, warnings = Hinweis."""
    now = clock.now()
    problems, warnings = [], []
    if row["status"] == "cancelled":
        problems.append("Diese Bestellung wurde storniert.")
    elif row["status"] == "picked_up":
        at = datetime.fromisoformat(row["picked_up_at"]).strftime("%H:%M")
        problems.append(f"Bereits abgeholt um {at} Uhr.")
    if row["day"] != now.date().isoformat():
        problems.append(f"Dieser Code gilt für den {clock.parse_date(row['day']).strftime('%d.%m.%Y')}, nicht für heute.")
    if kind == "rescue" and not problems:
        t = now.strftime("%H:%M")
        if not row["pickup_from"] <= t <= row["pickup_until"]:
            warnings.append(f"Ausserhalb der Abholzeit ({row['pickup_from']}–{row['pickup_until']} Uhr).")
    return {
        "code": row["pickup_code"],
        "type": kind,
        "type_label": "Vorbestellung" if kind == "preorder" else "Gerettete Portion",
        "menu_name": row["menu_name"],
        "guest_name": row["guest_name"],
        "guest_email": row["guest_email"],
        "day": row["day"],
        "price_cents": row["price_cents"],
        "status": row["status"],
        "valid": not problems,
        "problems": problems,
        "warnings": warnings,
    }


def _lookup_for_staff(db, raw_code: str):
    code = rules.normalize_code(raw_code)
    kind, row = _find(db, code)
    if row is None or row["canteen_id"] != current_user()["canteen_id"]:
        raise ApiError(f"Code «{code}» ist unbekannt.", 404)
    return kind, row


@bp.get("/pickup/<code>")
@login_required(*STAFF_ROLES)
def check_code(code):
    kind, row = _lookup_for_staff(get_db(), code)
    return _evaluate(kind, row)


@bp.post("/pickup/<code>/confirm")
@login_required(*STAFF_ROLES)
def confirm_pickup(code):
    db = get_db()
    with transaction(db):
        kind, row = _lookup_for_staff(db, code)
        result = _evaluate(kind, row)
        if not result["valid"]:
            raise ApiError(result["problems"][0], 409)
        table = "preorder" if kind == "preorder" else "rescue_reservation"
        db.execute(f"UPDATE {table} SET status = 'picked_up', picked_up_at = ? WHERE id = ?",
                   (clock.now().isoformat(), row["id"]))
    result["status"] = "picked_up"
    return result


@bp.get("/codes/<code>.svg")
@login_required()
def qr_code(code):
    """QR-Grafik zum Abhol-Code – nur für die Besitzerin/den Besitzer oder Personal."""
    db = get_db()
    user = current_user()
    kind, row = _find(db, rules.normalize_code(code))
    allowed = row is not None and row["canteen_id"] == user["canteen_id"] and (
        row["user_id"] == user["id"] or user["role"] in STAFF_ROLES)
    if not allowed:
        raise not_found("Code")
    buf = io.BytesIO()
    segno.make(row["pickup_code"], error="m").save(buf, kind="svg", scale=8, border=2, dark="#1d3b2a")
    return Response(buf.getvalue(), mimetype="image/svg+xml",
                    headers={"Cache-Control": "private, max-age=86400"})
