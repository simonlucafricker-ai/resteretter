"""US-05: Passwortlose Anmeldung mit Firmen-E-Mail (Magic Link) + Rollenprüfung."""
import hashlib
import re
import secrets
from datetime import datetime, timedelta
from functools import wraps

from flask import Blueprint, current_app, g, redirect, request, session, url_for

from . import clock, mailer, rules
from .db import get_db, transaction
from .errors import ApiError

bp = Blueprint("auth", __name__)

EMAIL_RE = re.compile(r"^[^@\s]+@([^@\s]+\.[^@\s]+)$")


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


# ---------------------------------------------------------------- Helfer für andere Module

def current_user():
    uid = session.get("user_id")
    if uid is None:
        return None
    if "user" not in g:
        g.user = get_db().execute("SELECT * FROM user WHERE id = ?", (uid,)).fetchone()
    return g.user


def current_canteen():
    return get_db().execute(
        "SELECT * FROM canteen WHERE id = ?", (current_user()["canteen_id"],)
    ).fetchone()


def login_required(*roles):
    """@login_required() = jede angemeldete Person, @login_required("kitchen") = nur diese Rolle(n)."""
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            user = current_user()
            if user is None:
                raise ApiError("Bitte zuerst anmelden.", 401)
            if roles and user["role"] not in roles:
                raise ApiError("Keine Berechtigung für diese Funktion.", 403)
            return view(*args, **kwargs)
        return wrapper
    return decorator


def user_to_dict(user, canteen):
    return {
        "id": user["id"],
        "email": user["email"],
        "name": user["name"],
        "role": user["role"],
        "canteen": {"id": canteen["id"], "name": canteen["name"], "order_cutoff": canteen["order_cutoff"]},
    }


# ---------------------------------------------------------------- Endpunkte

@bp.post("/api/auth/request-link")
def request_link():
    email = str((request.get_json(silent=True) or {}).get("email", "")).strip().lower()
    match = EMAIL_RE.match(email)
    if not match:
        raise ApiError("Bitte eine gültige E-Mail-Adresse eingeben.")

    db = get_db()
    known_user = db.execute("SELECT 1 FROM user WHERE email = ?", (email,)).fetchone()
    canteen = db.execute("SELECT 1 FROM canteen WHERE email_domain = ?", (match.group(1),)).fetchone()
    if not known_user and not canteen:
        raise ApiError(
            "Diese E-Mail-Adresse gehört zu keinem angeschlossenen Betrieb. "
            "Bitte melde dich mit deiner Firmen-E-Mail an.", 403)

    token = secrets.token_urlsafe(32)
    ttl = current_app.config["LOGIN_TOKEN_TTL_MIN"]
    expires = clock.now() + timedelta(minutes=ttl)
    with transaction(db):
        db.execute("INSERT INTO login_token (token_hash, email, expires_at) VALUES (?, ?, ?)",
                   (_hash(token), email, expires.isoformat()))

    link = url_for("auth.verify", token=token, _external=True)
    mailer.send_login_link(email, link)

    response = {"message": f"Wir haben dir einen Anmelde-Link an {email} geschickt. Er ist {ttl} Minuten gültig."}
    if current_app.config["DEMO_MODE"]:
        response["demo_link"] = link   # Im Demo-Modus gibt es keinen Mailversand
    return response


@bp.get("/auth/verify")
def verify():
    token = request.args.get("token", "")
    db = get_db()
    now = clock.now()
    with transaction(db):
        row = db.execute("SELECT * FROM login_token WHERE token_hash = ?", (_hash(token),)).fetchone()
        valid = (row is not None and row["used_at"] is None
                 and datetime.fromisoformat(row["expires_at"]) > now)
        if not valid:
            return redirect("/#/login?fehler=link")
        db.execute("UPDATE login_token SET used_at = ? WHERE token_hash = ?",
                   (now.isoformat(), row["token_hash"]))
        user_id = _get_or_create_user(db, row["email"], now)

    session.clear()
    session.permanent = True
    session["user_id"] = user_id
    return redirect("/#/")


def _get_or_create_user(db, email: str, now) -> int:
    user = db.execute("SELECT id FROM user WHERE email = ?", (email,)).fetchone()
    if user:
        return user["id"]
    canteen = db.execute("SELECT id FROM canteen WHERE email_domain = ?",
                         (email.split("@", 1)[1],)).fetchone()
    # Neue Personen sind immer Gäste; Küchen-/Kassenrollen vergibt der Betreiber
    cur = db.execute(
        "INSERT INTO user (email, name, role, canteen_id, created_at) VALUES (?, ?, 'guest', ?, ?)",
        (email, rules.display_name_from_email(email), canteen["id"], now.isoformat()))
    return cur.lastrowid


@bp.post("/api/auth/logout")
def logout():
    session.clear()
    return {"ok": True}


@bp.get("/api/auth/me")
def me():
    user = current_user()
    if user is None:
        return {"user": None}
    return {"user": user_to_dict(user, current_canteen())}
