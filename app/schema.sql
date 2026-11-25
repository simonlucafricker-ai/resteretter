-- ResteRetter MVP – Datenmodell (SQLite)
-- Zeiten werden als ISO-Strings in lokaler Zeit (Europe/Zurich) gespeichert.

CREATE TABLE IF NOT EXISTS canteen (
    id            INTEGER PRIMARY KEY,
    name          TEXT NOT NULL,
    email_domain  TEXT NOT NULL UNIQUE,          -- z.B. "muster-ag.ch": wer diese Domain hat, darf sich anmelden (US-05)
    order_cutoff  TEXT NOT NULL DEFAULT '10:00'  -- Bestellschluss pro Tag (US-02/03)
);

CREATE TABLE IF NOT EXISTS user (
    id          INTEGER PRIMARY KEY,
    email       TEXT NOT NULL UNIQUE,
    name        TEXT NOT NULL,
    role        TEXT NOT NULL CHECK (role IN ('guest', 'kitchen', 'cashier')),
    canteen_id  INTEGER NOT NULL REFERENCES canteen(id),
    created_at  TEXT NOT NULL
);

-- Einmal-Login-Links (US-05). Es wird nur der SHA-256-Hash des Tokens gespeichert.
CREATE TABLE IF NOT EXISTS login_token (
    token_hash  TEXT PRIMARY KEY,
    email       TEXT NOT NULL,
    expires_at  TEXT NOT NULL,
    used_at     TEXT
);

-- Menüplan (US-01, US-10). Ein Menü gehört zu genau einem Tag.
CREATE TABLE IF NOT EXISTS menu (
    id           INTEGER PRIMARY KEY,
    canteen_id   INTEGER NOT NULL REFERENCES canteen(id),
    day          TEXT NOT NULL,                 -- YYYY-MM-DD
    name         TEXT NOT NULL,
    description  TEXT NOT NULL DEFAULT '',
    price_cents  INTEGER NOT NULL CHECK (price_cents >= 0),
    allergens    TEXT NOT NULL DEFAULT '',      -- kommagetrennte Codes, siehe app/allergens.py
    created_at   TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_menu_day ON menu (canteen_id, day);

-- Vorbestellungen (US-02, US-03, US-04, US-13)
CREATE TABLE IF NOT EXISTS preorder (
    id            INTEGER PRIMARY KEY,
    user_id       INTEGER NOT NULL REFERENCES user(id),
    menu_id       INTEGER NOT NULL REFERENCES menu(id),
    day           TEXT NOT NULL,
    status        TEXT NOT NULL CHECK (status IN ('active', 'cancelled', 'picked_up')),
    pickup_code   TEXT NOT NULL UNIQUE,
    created_at    TEXT NOT NULL,
    updated_at    TEXT NOT NULL,
    picked_up_at  TEXT
);
-- Pro Gast und Tag höchstens eine gültige Vorbestellung
CREATE UNIQUE INDEX IF NOT EXISTS uq_preorder_user_day
    ON preorder (user_id, day) WHERE status <> 'cancelled';

-- Freigegebene Restportionen (US-12)
CREATE TABLE IF NOT EXISTS rescue_offer (
    id            INTEGER PRIMARY KEY,
    canteen_id    INTEGER NOT NULL REFERENCES canteen(id),
    menu_id       INTEGER NOT NULL UNIQUE REFERENCES menu(id),  -- ein Angebot pro Menü
    day           TEXT NOT NULL,
    portions      INTEGER NOT NULL CHECK (portions >= 0),
    discount_pct  INTEGER NOT NULL CHECK (discount_pct BETWEEN 1 AND 90),
    price_cents   INTEGER NOT NULL CHECK (price_cents >= 0),
    pickup_from   TEXT NOT NULL,                -- HH:MM
    pickup_until  TEXT NOT NULL,                -- HH:MM
    created_by    INTEGER NOT NULL REFERENCES user(id),
    created_at    TEXT NOT NULL
);

-- Reservationen von Restportionen (US-06, US-13)
CREATE TABLE IF NOT EXISTS rescue_reservation (
    id            INTEGER PRIMARY KEY,
    offer_id      INTEGER NOT NULL REFERENCES rescue_offer(id),
    user_id       INTEGER NOT NULL REFERENCES user(id),
    status        TEXT NOT NULL CHECK (status IN ('active', 'cancelled', 'picked_up')),
    pickup_code   TEXT NOT NULL UNIQUE,
    created_at    TEXT NOT NULL,
    picked_up_at  TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_reservation_user_offer
    ON rescue_reservation (offer_id, user_id) WHERE status <> 'cancelled';

-- Tageserfassung produziert / ausgegeben / entsorgt (US-14)
CREATE TABLE IF NOT EXISTS daily_tally (
    menu_id     INTEGER PRIMARY KEY REFERENCES menu(id),
    canteen_id  INTEGER NOT NULL REFERENCES canteen(id),
    day         TEXT NOT NULL,
    produced    INTEGER NOT NULL CHECK (produced >= 0),
    issued      INTEGER NOT NULL CHECK (issued >= 0),
    wasted      INTEGER NOT NULL CHECK (wasted >= 0),
    updated_by  INTEGER NOT NULL REFERENCES user(id),
    updated_at  TEXT NOT NULL
);

-- Technische Einstellungen, z.B. der Versatz der Demo-Uhr (für alle Server-Prozesse gleich)
CREATE TABLE IF NOT EXISTS setting (
    key    TEXT PRIMARY KEY,
    value  TEXT NOT NULL
);
