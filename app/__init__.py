"""ResteRetter – MVP. Flask-App-Fabrik."""
import os
import secrets
import sqlite3
from datetime import timedelta

from flask import Flask, jsonify, request, send_from_directory
from werkzeug.exceptions import HTTPException

from . import auth, codes, db, kitchen, menus, preorders, rescue
from .errors import ApiError


def create_app(config: dict | None = None) -> Flask:
    app = Flask(__name__, static_folder="static", static_url_path="/static")
    app.config.update(
        SECRET_KEY=os.environ.get("RR_SECRET_KEY"),
        DATABASE=os.environ.get("RR_DATABASE", os.path.join(app.instance_path, "resteretter.sqlite")),
        DEMO_MODE=os.environ.get("RR_DEMO_MODE", "1") == "1",
        TIMEZONE=os.environ.get("RR_TIMEZONE", "Europe/Zurich"),
        LOGIN_TOKEN_TTL_MIN=15,
        PERMANENT_SESSION_LIFETIME=timedelta(days=30),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("RR_SECURE_COOKIES") == "1",   # online mit HTTPS: 1
        JSON_AS_ASCII=False,
    )
    if config:
        app.config.update(config)
    os.makedirs(app.instance_path, exist_ok=True)
    if not app.config["SECRET_KEY"]:
        app.config["SECRET_KEY"] = _load_or_create_secret_key(app.instance_path)

    db.init_app(app)
    for module in (auth, menus, preorders, rescue, kitchen, codes):
        app.register_blueprint(module.bp)
    if app.config["DEMO_MODE"]:
        from . import demo
        app.register_blueprint(demo.bp)

        @app.before_request
        def keep_demo_menus_current():
            """Einmal pro Tag: leere aktuelle Woche mit den Menüs der letzten Woche füllen (nur Demo)."""
            from . import clock
            from .db import get_db
            from .seed import ensure_current_week_menus
            today = clock.today()
            if app.config.get("_DEMO_MENUS_CHECKED") == today:
                return
            try:
                ensure_current_week_menus(get_db(), today)
            except sqlite3.OperationalError:   # Datenbank noch nicht angelegt
                return
            app.config["_DEMO_MENUS_CHECKED"] = today

    @app.get("/")
    def index():
        return send_from_directory(app.static_folder, "index.html")

    @app.get("/api/config")
    def public_config():
        return {"demo_mode": app.config["DEMO_MODE"]}

    @app.errorhandler(ApiError)
    def handle_api_error(err: ApiError):
        return jsonify(error=err.message), err.status

    @app.errorhandler(HTTPException)
    def handle_http_error(err: HTTPException):
        if request.path.startswith("/api/"):
            return jsonify(error=err.description), err.code
        return err

    return app


def _load_or_create_secret_key(instance_path: str) -> str:
    """Zufälliger Schlüssel für die Session-Cookies, einmal erzeugt und in instance/secret_key gespeichert.

    So hat jede Installation (Laptop, Server) ihren eigenen Schlüssel, und Logins überleben Neustarts.
    Die Datei gehört nicht ins Repository/ZIP (siehe .gitignore).
    """
    path = os.path.join(instance_path, "secret_key")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            key = f.read().strip()
        if key:
            return key
    key = secrets.token_hex(32)
    with open(path, "w", encoding="utf-8") as f:
        f.write(key)
    return key
