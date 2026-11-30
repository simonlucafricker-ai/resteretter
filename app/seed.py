"""Demo-Daten für Sprint-Reviews und Usability-Tests.

Fiktiver Betrieb «Personalrestaurant Muster AG» mit Domain muster-ag.ch.
Jede Adresse @muster-ag.ch kann sich als Gast anmelden.
"""
import random
import sqlite3
from datetime import date, datetime, timedelta

from . import rules
from .db import transaction

DOMAIN = "muster-ag.ch"
STAFF = [
    ("kueche@muster-ag.ch", "Marco Bianchi (Küchenchef)", "kitchen"),
    ("kasse@muster-ag.ch", "Sandra Frei (Kasse)", "cashier"),
]
GUESTS = ["anna.muster", "ben.keller", "chiara.rossi", "david.meier", "elena.huber", "fabio.steiner",
          "gina.weber", "hans.schmid", "ines.baumann", "jonas.brunner", "lea.fischer", "nico.graf"]

# Pro Wochentag: (Name, Beschreibung, Preis in Rappen, Allergene)
WEEK_MENUS = [
    [("Menü Fleisch", "Pouletbrust an Zitronen-Rahmsauce, Basmatireis, Marktgemüse", 1390, "milch,sellerie"),
     ("Menü Vegi", "Gemüse-Curry mit Kichererbsen und Kokosmilch, Jasminreis", 1190, "soja"),
     ("Tagessuppe & Salat", "Kürbissuppe mit Kernen, grüner Salat mit Hausdressing", 890, "senf,sellerie")],
    [("Menü Fleisch", "Zürcher Geschnetzeltes, Butterrösti, Rüebli", 1590, "milch,sellerie"),
     ("Menü Vegi", "Spinat-Ricotta-Cannelloni, Tomatensauce, Parmesan", 1250, "gluten,milch,eier"),
     ("Tagessuppe & Salat", "Minestrone, Randensalat mit Baumnüssen", 890, "sellerie,schalenfruechte")],
    [("Menü Fleisch", "Rindsragout an Rotweinsauce, Kartoffelstock, Bohnen", 1490, "milch,sulfite,sellerie"),
     ("Menü Vegi", "Älplermagronen mit Apfelmus und Röstzwiebeln", 1190, "gluten,milch,eier"),
     ("Tagessuppe & Salat", "Linsensuppe, Gurkensalat mit Dill", 890, "sellerie,senf")],
    [("Menü Fisch", "Egli-Knusperfilets, Petersilienkartoffeln, Sauce Tartare", 1590, "fisch,gluten,eier,senf"),
     ("Menü Vegi", "Falafel-Bowl mit Hummus, Bulgur und Tahini", 1250, "gluten,sesam"),
     ("Tagessuppe & Salat", "Tomatensuppe, Blattsalat mit Kernen", 890, "sellerie")],
    [("Menü Fleisch", "Schweinsschnitzel paniert, Pommes frites, Salatgarnitur", 1490, "gluten,eier"),
     ("Menü Vegi", "Pilzrisotto mit Bergkäse und Rucola", 1250, "milch,sulfite"),
     ("Tagessuppe & Salat", "Gerstensuppe, Karotten-Apfel-Salat", 890, "gluten,sellerie")],
]


def ensure_demo_data(db, today: date) -> bool:
    """Legt Demo-Daten an, falls die Datenbank noch leer ist. True = neu angelegt.

    Starten auf dem Server zwei Prozesse gleichzeitig, scheitert der zweite an der eindeutigen
    Kantinen-Domain – das ist dann kein Fehler, die Daten sind ja schon da.
    """
    if db.execute("SELECT COUNT(*) FROM canteen").fetchone()[0]:
        return False
    try:
        seed_demo(db, today)
    except sqlite3.IntegrityError:
        return False
    return True


def ensure_current_week_menus(db, today: date) -> int:
    """Demo: Hat die aktuelle Woche keine Menüs, werden die Menüs der letzten Woche mit Menüs übernommen.

    Ohne das veralten die Demo-Daten: Eine Woche nach dem ersten Start wäre der Menüplan leer.
    Bestehende Daten (Bestellungen, Tageserfassung) bleiben unverändert. Rückgabe: Anzahl kopierter Menüs.
    """
    monday = today - timedelta(days=today.weekday())
    friday = monday + timedelta(days=4)
    if db.execute("SELECT 1 FROM menu WHERE day BETWEEN ? AND ? LIMIT 1",
                  (monday.isoformat(), friday.isoformat())).fetchone():
        return 0
    last = db.execute("SELECT MAX(day) FROM menu WHERE day < ?", (monday.isoformat(),)).fetchone()[0]
    if last is None:
        return 0
    last_day = date.fromisoformat(last)
    source_monday = last_day - timedelta(days=last_day.weekday())
    delta = monday - source_monday
    created = datetime.combine(today, datetime.min.time()).isoformat()
    with transaction(db):
        # erneut prüfen: ein zweiter Server-Prozess könnte gleichzeitig kopiert haben
        if db.execute("SELECT 1 FROM menu WHERE day BETWEEN ? AND ? LIMIT 1",
                      (monday.isoformat(), friday.isoformat())).fetchone():
            return 0
        rows = db.execute("SELECT * FROM menu WHERE day BETWEEN ? AND ? ORDER BY day, id",
                          (source_monday.isoformat(), (source_monday + timedelta(days=4)).isoformat())).fetchall()
        for r in rows:
            db.execute(
                "INSERT INTO menu (canteen_id, day, name, description, price_cents, allergens, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (r["canteen_id"], (date.fromisoformat(r["day"]) + delta).isoformat(), r["name"],
                 r["description"], r["price_cents"], r["allergens"], created))
    return len(rows)


def seed_demo(db, today: date, cutoff: str = "10:00"):
    rnd = random.Random(42)   # reproduzierbare Demo-Daten
    now = datetime.combine(today, datetime.min.time()).isoformat()

    db.execute("BEGIN IMMEDIATE")
    try:
        canteen_id = db.execute(
            "INSERT INTO canteen (name, email_domain, order_cutoff) VALUES (?, ?, ?)",
            ("Personalrestaurant Muster AG", DOMAIN, cutoff)).lastrowid
        for email, name, role in STAFF:
            db.execute("INSERT INTO user (email, name, role, canteen_id, created_at) VALUES (?, ?, ?, ?, ?)",
                       (email, name, role, canteen_id, now))
        kitchen_id = db.execute("SELECT id FROM user WHERE role = 'kitchen'").fetchone()[0]
        guest_ids = [
            db.execute("INSERT INTO user (email, name, role, canteen_id, created_at) VALUES (?, ?, 'guest', ?, ?)",
                       (f"{g}@{DOMAIN}", rules.display_name_from_email(g), canteen_id, now)).lastrowid
            for g in GUESTS
        ]

        # Menüs für Vorwoche und aktuelle Woche; die nächste Woche bleibt leer (Demo «Vorwoche kopieren»)
        this_monday = today - timedelta(days=today.weekday())
        for monday in (this_monday - timedelta(days=7), this_monday):
            for i, menus in enumerate(WEEK_MENUS):
                day = monday + timedelta(days=i)
                for name, desc, price, allergens in menus:
                    menu_id = db.execute(
                        "INSERT INTO menu (canteen_id, day, name, description, price_cents, allergens, created_at) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (canteen_id, day.isoformat(), name, desc, price, allergens, now)).lastrowid
                    _seed_bookings(db, rnd, menu_id, day, today, guest_ids, kitchen_id)
        db.execute("COMMIT")
    except BaseException:
        db.execute("ROLLBACK")
        raise


def _seed_bookings(db, rnd, menu_id, day, today, guest_ids, kitchen_id):
    """Einige Vorbestellungen (ausser für anna.muster = guest_ids[0], damit die Demo sauber startet)."""
    if day > today + timedelta(days=2):
        return
    used = {r[0] for r in db.execute("SELECT user_id FROM preorder WHERE day = ?", (day.isoformat(),))}
    candidates = [g for g in guest_ids[1:] if g not in used]
    ordered = rnd.sample(candidates, k=min(len(candidates), rnd.randint(2, 4)))
    status = "picked_up" if day < today else "active"
    for user_id in ordered:
        ts = datetime.combine(day, datetime.min.time()).replace(hour=8).isoformat()
        db.execute(
            "INSERT INTO preorder (user_id, menu_id, day, status, pickup_code, created_at, updated_at, picked_up_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user_id, menu_id, day.isoformat(), status, rules.new_pickup_code(rules.PREFIX_PREORDER), ts, ts,
             ts if status == "picked_up" else None))

    if day < today:   # Tageserfassung für vergangene Tage
        produced = rnd.randint(35, 60)
        wasted = rnd.randint(2, 9)
        db.execute(
            "INSERT INTO daily_tally (menu_id, canteen_id, day, produced, issued, wasted, updated_by, updated_at) "
            "SELECT ?, canteen_id, ?, ?, ?, ?, ?, ? FROM menu WHERE id = ?",
            (menu_id, day.isoformat(), produced, produced - wasted, wasted, kitchen_id,
             datetime.combine(day, datetime.min.time()).replace(hour=15).isoformat(), menu_id))
