/*
 * ResteRetter – Demo-Backend im Browser (für die Offline-Demo ohne Server).
 *
 * Bildet die Flask-API (app/*.py) mit denselben Regeln und Antworten nach, speichert aber im
 * localStorage des Browsers. Das Frontend (app/static/app.js) bleibt unverändert: es ruft statt
 * fetch() einfach window.RR_MOCK(path, {method, body}) auf.
 *
 * Grenzen der Demo: Jeder Browser hat seine eigenen Daten (kein Austausch zwischen Geräten),
 * kein echtes Login. Massgeblich ist die Flask-App mit ihren automatisierten Tests.
 */
(function () {
  'use strict';

  const STORE_KEY = 'resteretter-demo-v1';
  const DOMAIN = 'muster-ag.ch';
  const CUTOFF = '10:00';
  const CANTEEN = { id: 1, name: 'Personalrestaurant Muster AG', order_cutoff: CUTOFF };
  const ALLERGENS = {
    gluten: 'Gluten', krebstiere: 'Krebstiere', eier: 'Eier', fisch: 'Fisch', erdnuesse: 'Erdnüsse',
    soja: 'Soja', milch: 'Milch/Laktose', schalenfruechte: 'Schalenfrüchte', sellerie: 'Sellerie',
    senf: 'Senf', sesam: 'Sesam', sulfite: 'Sulfite', lupinen: 'Lupinen', weichtiere: 'Weichtiere',
  };
  const STAFF = [
    ['kueche@muster-ag.ch', 'Marco Bianchi (Küchenchef)', 'kitchen'],
    ['kasse@muster-ag.ch', 'Sandra Frei (Kasse)', 'cashier'],
  ];
  const GUESTS = ['anna.muster', 'ben.keller', 'chiara.rossi', 'david.meier', 'elena.huber', 'fabio.steiner',
    'gina.weber', 'hans.schmid', 'ines.baumann', 'jonas.brunner', 'lea.fischer', 'nico.graf'];
  const WEEK_MENUS = [
    [['Menü Fleisch', 'Pouletbrust an Zitronen-Rahmsauce, Basmatireis, Marktgemüse', 1390, 'milch,sellerie'],
      ['Menü Vegi', 'Gemüse-Curry mit Kichererbsen und Kokosmilch, Jasminreis', 1190, 'soja'],
      ['Tagessuppe & Salat', 'Kürbissuppe mit Kernen, grüner Salat mit Hausdressing', 890, 'senf,sellerie']],
    [['Menü Fleisch', 'Zürcher Geschnetzeltes, Butterrösti, Rüebli', 1590, 'milch,sellerie'],
      ['Menü Vegi', 'Spinat-Ricotta-Cannelloni, Tomatensauce, Parmesan', 1250, 'gluten,milch,eier'],
      ['Tagessuppe & Salat', 'Minestrone, Randensalat mit Baumnüssen', 890, 'sellerie,schalenfruechte']],
    [['Menü Fleisch', 'Rindsragout an Rotweinsauce, Kartoffelstock, Bohnen', 1490, 'milch,sulfite,sellerie'],
      ['Menü Vegi', 'Älplermagronen mit Apfelmus und Röstzwiebeln', 1190, 'gluten,milch,eier'],
      ['Tagessuppe & Salat', 'Linsensuppe, Gurkensalat mit Dill', 890, 'sellerie,senf']],
    [['Menü Fisch', 'Egli-Knusperfilets, Petersilienkartoffeln, Sauce Tartare', 1590, 'fisch,gluten,eier,senf'],
      ['Menü Vegi', 'Falafel-Bowl mit Hummus, Bulgur und Tahini', 1250, 'gluten,sesam'],
      ['Tagessuppe & Salat', 'Tomatensuppe, Blattsalat mit Kernen', 890, 'sellerie']],
    [['Menü Fleisch', 'Schweinsschnitzel paniert, Pommes frites, Salatgarnitur', 1490, 'gluten,eier'],
      ['Menü Vegi', 'Pilzrisotto mit Bergkäse und Rucola', 1250, 'milch,sulfite'],
      ['Tagessuppe & Salat', 'Gerstensuppe, Karotten-Apfel-Salat', 890, 'gluten,sellerie']],
  ];

  // ------------------------------------------------------------------ Zeit (wie app/clock.py)
  const pad = (n) => String(n).padStart(2, '0');
  const isoDate = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  const hhmm = (d) => `${pad(d.getHours())}:${pad(d.getMinutes())}`;
  const isoDT = (d) => `${isoDate(d)}T${hhmm(d)}:${pad(d.getSeconds())}`;
  const parseDay = (s) => { const [y, m, d] = s.split('-').map(Number); return new Date(y, m - 1, d); };
  const addDays = (d, n) => { const x = new Date(d); x.setDate(x.getDate() + n); return x; };
  const startOfDay = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate());
  const weekStart = (d) => addDays(startOfDay(d), -((d.getDay() + 6) % 7));
  const isoWeek = (date) => {
    const d = new Date(Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()));
    const day = d.getUTCDay() || 7;
    d.setUTCDate(d.getUTCDate() + 4 - day);
    return Math.ceil(((d - new Date(Date.UTC(d.getUTCFullYear(), 0, 1))) / 86400000 + 1) / 7);
  };
  const now = () => new Date(Date.now() + (db.clockOffsetS || 0) * 1000);
  const today = () => isoDate(now());
  const cutoffDate = (day) => { const d = parseDay(day); const [h, m] = CUTOFF.split(':').map(Number); d.setHours(h, m, 0, 0); return d; };
  const orderingOpen = (day) => now() < cutoffDate(day);
  const rescuePrice = (cents, pct) => Math.floor((cents * (100 - pct) + 500) / 1000) * 10;   // wie rules.py
  const validDay = (s) => /^\d{4}-\d{2}-\d{2}$/.test(String(s)) && !isNaN(parseDay(s));
  const validTime = (s) => /^([01]\d|2[0-3]):[0-5]\d$/.test(String(s));

  // ------------------------------------------------------------------ Hilfen
  function err(message, status = 400) { const e = new Error(message); e.status = status; return e; }
  const clone = (x) => JSON.parse(JSON.stringify(x));
  const CODE_ALPHABET = '23456789ABCDEFGHJKMNPQRSTUVWXYZ';
  function newCode(d, prefix) {
    let code;
    do {
      code = `${prefix}-${Array.from({ length: 6 }, () => CODE_ALPHABET[Math.floor(Math.random() * CODE_ALPHABET.length)]).join('')}`;
    } while (d.preorders.some((p) => p.pickup_code === code) || d.reservations.some((r) => r.pickup_code === code));
    return code;
  }
  function normalizeCode(raw) {
    let c = String(raw || '').trim().toUpperCase().replace(/\s/g, '');
    if (c.length === 7 && 'VR'.includes(c[0])) c = `${c[0]}-${c.slice(1)}`;
    return c;
  }
  const displayName = (email) => email.split('@')[0].replace(/[_-]/g, '.').split('.').filter(Boolean)
    .map((p) => p[0].toUpperCase() + p.slice(1)).join(' ') || email;
  function mulberry32(a) {   // reproduzierbarer Zufall für die Demo-Daten
    return () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }
  function intIn(value, field, lo, hi) {
    const n = Number(value);
    if (String(value ?? '').trim() === '' || !Number.isInteger(n)) throw err(`${field} muss eine ganze Zahl sein.`);
    if (n < lo || n > hi) throw err(`${field} muss zwischen ${lo} und ${hi} liegen.`);
    return n;
  }

  // ------------------------------------------------------------------ Speicher
  function seed() {
    const real = new Date();
    const rnd = mulberry32(42);
    const d = { seq: 1, clockOffsetS: 0, session: null, tokens: {}, users: [], menus: [], preorders: [],
      offers: [], reservations: [], tallies: {} };
    const id = () => d.seq++;
    STAFF.forEach(([email, name, role]) => d.users.push({ id: id(), email, name, role }));
    const guestIds = GUESTS.map((g) => {
      const u = { id: id(), email: `${g}@${DOMAIN}`, name: displayName(`${g}@${DOMAIN}`), role: 'guest' };
      d.users.push(u);
      return u.id;
    });
    const todayD = startOfDay(real);
    const thisMonday = weekStart(todayD);
    for (const monday of [addDays(thisMonday, -7), thisMonday]) {
      WEEK_MENUS.forEach((menus, i) => {
        const dayD = addDays(monday, i);
        const day = isoDate(dayD);
        menus.forEach(([name, description, price, allergens]) => {
          const m = { id: id(), day, name, description, price_cents: price, allergens: allergens.split(',').filter(Boolean) };
          d.menus.push(m);
          if (dayD > addDays(todayD, 2)) return;
          // Vorbestellungen anderer Gäste (Anna = guestIds[0] bleibt frei für die Demo)
          const used = new Set(d.preorders.filter((p) => p.day === day).map((p) => p.user_id));
          const candidates = guestIds.slice(1).filter((g) => !used.has(g));
          for (let k = candidates.length - 1; k > 0; k--) { const j = Math.floor(rnd() * (k + 1)); [candidates[k], candidates[j]] = [candidates[j], candidates[k]]; }
          const count = Math.min(candidates.length, 2 + Math.floor(rnd() * 3));
          const status = dayD < todayD ? 'picked_up' : 'active';
          candidates.slice(0, count).forEach((uid) => d.preorders.push({
            id: id(), user_id: uid, menu_id: m.id, day, status, pickup_code: newCode(d, 'V'),
            created_at: `${day}T08:00:00`, picked_up_at: status === 'picked_up' ? `${day}T12:00:00` : null,
          }));
          if (dayD < todayD) {
            const produced = 35 + Math.floor(rnd() * 26);
            const wasted = 2 + Math.floor(rnd() * 8);
            d.tallies[m.id] = { produced, issued: produced - wasted, wasted };
          }
        });
      });
    }
    return d;
  }

  function load() {
    try { const raw = localStorage.getItem(STORE_KEY); if (raw) return JSON.parse(raw); } catch (e) { /* privater Modus o.ä. */ }
    return null;
  }
  function save() { try { localStorage.setItem(STORE_KEY, JSON.stringify(db)); } catch (e) { /* nur im Speicher */ } }

  let db = load();
  if (!db || !Array.isArray(db.menus)) { db = seed(); save(); }

  /** Wie seed.ensure_current_week_menus: leere aktuelle Woche übernimmt die Menüs der letzten Woche. */
  function ensureCurrentWeekMenus() {
    const monday = weekStart(now());
    const mon = isoDate(monday); const fri = isoDate(addDays(monday, 4));
    if (db.menus.some((m) => m.day >= mon && m.day <= fri)) return;
    const older = db.menus.filter((m) => m.day < mon).map((m) => m.day).sort();
    if (!older.length) return;
    const srcMonday = weekStart(parseDay(older[older.length - 1]));
    const delta = Math.round((monday - srcMonday) / 86400000);
    const srcFri = isoDate(addDays(srcMonday, 4));
    db.menus.filter((m) => m.day >= isoDate(srcMonday) && m.day <= srcFri).forEach((m) => {
      db.menus.push({ ...clone(m), id: db.seq++, day: isoDate(addDays(parseDay(m.day), delta)) });
    });
    save();
  }

  // ------------------------------------------------------------------ Lesen & Formatieren
  const userById = (id) => db.users.find((u) => u.id === id);
  const menuById = (id) => db.menus.find((m) => m.id === Number(id));
  const currentUser = () => (db.session ? userById(db.session) : null);
  function need(...roles) {
    const u = currentUser();
    if (!u) throw err('Bitte zuerst anmelden.', 401);
    if (roles.length && !roles.includes(u.role)) throw err('Keine Berechtigung für diese Funktion.', 403);
    return u;
  }
  const menuDict = (m) => ({ id: m.id, day: m.day, name: m.name, description: m.description, price_cents: m.price_cents, allergens: [...m.allergens] });
  const loadMenu = (id) => { const m = menuById(id); if (!m) throw err('Menü nicht gefunden.', 404); return m; };
  const preorderDict = (p) => ({ id: p.id, day: p.day, status: p.status, pickup_code: p.pickup_code, picked_up_at: p.picked_up_at, menu: menuDict(menuById(p.menu_id)) });
  const reservedCount = (offerId) => db.reservations.filter((r) => r.offer_id === offerId && r.status !== 'cancelled').length;
  const offerOpen = (o) => o.day === today() && hhmm(now()) < o.pickup_until;
  function offerDict(o) {
    const m = menuById(o.menu_id);
    const u = currentUser();
    const reserved = reservedCount(o.id);
    const mine = u && db.reservations.find((r) => r.offer_id === o.id && r.user_id === u.id && r.status !== 'cancelled');
    return {
      id: o.id, day: o.day, menu: { id: m.id, name: m.name, description: m.description, price_cents: m.price_cents },
      portions: o.portions, reserved, available: Math.max(o.portions - reserved, 0), discount_pct: o.discount_pct,
      price_cents: o.price_cents, pickup_from: o.pickup_from, pickup_until: o.pickup_until, open: offerOpen(o),
      my_reservation: mine ? { id: mine.id, pickup_code: mine.pickup_code, status: mine.status } : null,
    };
  }
  const hasBookings = (menuId) => db.preorders.some((p) => p.menu_id === menuId && p.status !== 'cancelled')
    || db.offers.some((o) => o.menu_id === menuId);
  const issuedCounts = (menuId) => ({
    preorders_picked_up: db.preorders.filter((p) => p.menu_id === menuId && p.status === 'picked_up').length,
    rescued_picked_up: db.reservations.filter((r) => r.status === 'picked_up' && db.offers.find((o) => o.id === r.offer_id)?.menu_id === menuId).length,
  });

  function parseMenu(data) {
    const name = String(data.name ?? '').trim();
    if (!name) throw err('Bitte einen Menünamen angeben.');
    if (name.length > 80) throw err('Der Menüname darf höchstens 80 Zeichen lang sein.');
    const price = Math.round(parseFloat(data.price_chf) * 100);
    if (Number.isNaN(price)) throw err('Bitte einen gültigen Preis in CHF angeben.');
    if (price < 0 || price > 10000) throw err('Der Preis muss zwischen CHF 0 und CHF 100 liegen.');
    const allergens = data.allergens || [];
    const unknown = allergens.filter((a) => !(a in ALLERGENS));
    if (unknown.length) throw err(`Unbekannte Allergene: ${unknown.join(', ')}`);
    if (!validDay(data.day)) throw err('Tag ist ungültig (erwartet JJJJ-MM-TT).');
    if (data.day < today()) throw err('Menüs können nicht für vergangene Tage erfasst werden.');
    const wd = parseDay(data.day).getDay();
    if (wd === 0 || wd === 6) throw err('Menüs können nur für Montag bis Freitag erfasst werden.');
    return { day: data.day, name, description: String(data.description ?? '').trim().slice(0, 300), price_cents: price, allergens: [...new Set(allergens)].sort() };
  }

  function findCode(raw) {
    const code = normalizeCode(raw);
    const p = code.startsWith('V-') && db.preorders.find((x) => x.pickup_code === code);
    if (p) { const m = menuById(p.menu_id); return { kind: 'preorder', row: p, menu: m, day: p.day, price: m.price_cents, from: null, until: null }; }
    const r = code.startsWith('R-') && db.reservations.find((x) => x.pickup_code === code);
    if (r) { const o = db.offers.find((x) => x.id === r.offer_id); return { kind: 'rescue', row: r, menu: menuById(o.menu_id), day: o.day, price: o.price_cents, from: o.pickup_from, until: o.pickup_until }; }
    throw err(`Code «${code}» ist unbekannt.`, 404);
  }
  function evaluate(f) {
    const n = now();
    const problems = []; const warnings = [];
    if (f.row.status === 'cancelled') problems.push('Diese Bestellung wurde storniert.');
    else if (f.row.status === 'picked_up') problems.push(`Bereits abgeholt um ${f.row.picked_up_at.slice(11, 16)} Uhr.`);
    if (f.day !== isoDate(n)) problems.push(`Dieser Code gilt für den ${parseDay(f.day).toLocaleDateString('de-CH')}, nicht für heute.`);
    if (f.kind === 'rescue' && !problems.length && !(f.from <= hhmm(n) && hhmm(n) <= f.until)) {
      warnings.push(`Ausserhalb der Abholzeit (${f.from}–${f.until} Uhr).`);
    }
    const guest = userById(f.row.user_id);
    return {
      code: f.row.pickup_code, type: f.kind, type_label: f.kind === 'preorder' ? 'Vorbestellung' : 'Gerettete Portion',
      menu_name: f.menu.name, guest_name: guest.name, guest_email: guest.email, day: f.day, price_cents: f.price,
      status: f.row.status, valid: !problems.length, problems, warnings,
    };
  }

  // ------------------------------------------------------------------ Endpunkte (wie die Flask-Blueprints)
  const routes = [];
  const on = (method, pattern, handler) => routes.push({ method, re: new RegExp(`^${pattern}$`), handler });

  on('GET', '/api/config', () => ({ demo_mode: true, static_demo: true }));
  on('GET', '/api/meta', () => ({ allergens: ALLERGENS }));

  // US-05 Login
  on('GET', '/api/auth/me', () => {
    const u = currentUser();
    return { user: u ? { id: u.id, email: u.email, name: u.name, role: u.role, canteen: CANTEEN } : null };
  });
  on('POST', '/api/auth/request-link', ({ body }) => {
    const email = String(body.email ?? '').trim().toLowerCase();
    const m = /^[^@\s]+@([^@\s]+\.[^@\s]+)$/.exec(email);
    if (!m) throw err('Bitte eine gültige E-Mail-Adresse eingeben.');
    if (!db.users.some((u) => u.email === email) && m[1] !== DOMAIN) {
      throw err('Diese E-Mail-Adresse gehört zu keinem angeschlossenen Betrieb. Bitte melde dich mit deiner Firmen-E-Mail an.', 403);
    }
    const token = Math.random().toString(36).slice(2) + Date.now().toString(36);
    db.tokens[token] = { email, expires: now().getTime() + 15 * 60000, used: false };
    return { message: `Wir haben dir einen Anmelde-Link an ${email} geschickt. Er ist 15 Minuten gültig.`, demo_token: token };
  });
  on('POST', '/api/auth/verify', ({ body }) => {
    const t = db.tokens[body.token];
    if (!t || t.used || t.expires < now().getTime()) throw err('Der Anmelde-Link ist ungültig, abgelaufen oder wurde schon verwendet.');
    t.used = true;
    let u = db.users.find((x) => x.email === t.email);
    if (!u) { u = { id: db.seq++, email: t.email, name: displayName(t.email), role: 'guest' }; db.users.push(u); }
    db.session = u.id;
    return { ok: true };
  });
  on('POST', '/api/auth/logout', () => { db.session = null; return { ok: true }; });

  // Demo-Uhr & Reset
  on('GET', '/api/demo/clock', () => ({ now: isoDT(now()), offset_s: db.clockOffsetS || 0 }));
  on('POST', '/api/demo/clock', ({ body }) => {
    if (body.reset) db.clockOffsetS = 0;
    else {
      if (!validTime(body.time)) throw err('Uhrzeit ist ungültig (erwartet HH:MM).');
      const real = new Date();
      const [h, m] = body.time.split(':').map(Number);
      const target = new Date(real.getFullYear(), real.getMonth(), real.getDate(), h, m, 0);
      db.clockOffsetS = Math.round((target - real) / 1000);
    }
    return { now: isoDT(now()), offset_s: db.clockOffsetS };
  });
  on('POST', '/api/demo/reset', () => { db = seed(); return { ok: true }; });

  // US-01 / US-10 Menüplan
  on('GET', '/api/menus', ({ query }) => {
    need();
    const ref = query.get('week') && validDay(query.get('week')) ? parseDay(query.get('week')) : parseDay(today());
    const start = weekStart(ref);
    const days = [0, 1, 2, 3, 4].map((i) => {
      const day = isoDate(addDays(start, i));
      return { date: day, cutoff: isoDT(cutoffDate(day)), ordering_open: orderingOpen(day),
        menus: db.menus.filter((m) => m.day === day).map(menuDict) };
    });
    return { week_start: isoDate(start), iso_week: isoWeek(start), prev_week: isoDate(addDays(start, -7)),
      next_week: isoDate(addDays(start, 7)), today: today(), days };
  });
  on('POST', '/api/menus', ({ body }) => {
    need('kitchen');
    const m = { id: db.seq++, ...parseMenu(body) };
    db.menus.push(m);
    return menuDict(m);
  });
  on('PUT', '/api/menus/(\\d+)', ({ params, body }) => {
    need('kitchen');
    const existing = loadMenu(params[0]);
    const m = parseMenu(body);
    if (m.day !== existing.day && hasBookings(existing.id)) throw err('Für dieses Menü gibt es bereits Bestellungen – der Tag kann nicht mehr geändert werden.', 409);
    Object.assign(existing, m);
    return menuDict(existing);
  });
  on('DELETE', '/api/menus/(\\d+)', ({ params }) => {
    need('kitchen');
    const m = loadMenu(params[0]);
    if (hasBookings(m.id)) throw err('Für dieses Menü gibt es bereits Bestellungen – es kann nicht gelöscht werden.', 409);
    db.menus = db.menus.filter((x) => x.id !== m.id);
    delete db.tallies[m.id];
    return { ok: true };
  });
  on('POST', '/api/menus/copy-week', ({ body }) => {
    need('kitchen');
    if (!validDay(body.source_week) || !validDay(body.target_week)) throw err('Woche ist ungültig.');
    const src = weekStart(parseDay(body.source_week));
    const dst = weekStart(parseDay(body.target_week));
    if (+src === +dst) throw err('Quell- und Zielwoche müssen verschieden sein.');
    const delta = Math.round((dst - src) / 86400000);
    const srcEnd = isoDate(addDays(src, 4));
    let copied = 0; let skipped = 0;
    db.menus.filter((m) => m.day >= isoDate(src) && m.day <= srcEnd).forEach((m) => {
      const day = isoDate(addDays(parseDay(m.day), delta));
      if (day < today() || db.menus.some((x) => x.day === day && x.name === m.name)) { skipped++; return; }
      db.menus.push({ ...clone(m), id: db.seq++, day });
      copied++;
    });
    return { copied, skipped };
  });

  // US-02 / US-03 / US-04 Vorbestellungen
  const ownPreorder = (u, id) => {
    const p = db.preorders.find((x) => x.id === Number(id) && x.user_id === u.id);
    if (!p) throw err('Vorbestellung nicht gefunden.', 404);
    return p;
  };
  const ensureOpen = (day, action) => {
    if (!orderingOpen(day)) throw err(`Bestellschluss (${CUTOFF} Uhr) ist vorbei – ${action} ist für diesen Tag nicht mehr möglich.`, 409);
  };
  on('GET', '/api/preorders/mine', ({ query }) => {
    const u = need('guest');
    const from = query.get('from') && validDay(query.get('from')) ? query.get('from') : today();
    return { preorders: db.preorders.filter((p) => p.user_id === u.id && p.day >= from && p.status !== 'cancelled')
      .sort((a, b) => a.day.localeCompare(b.day)).map(preorderDict) };
  });
  on('POST', '/api/preorders', ({ body }) => {
    const u = need('guest');
    const m = loadMenu(body.menu_id);
    ensureOpen(m.day, 'Vorbestellen');
    if (db.preorders.some((p) => p.user_id === u.id && p.day === m.day && p.status !== 'cancelled')) {
      throw err('Du hast für diesen Tag bereits ein Menü vorbestellt. Du kannst die bestehende Bestellung ändern.', 409);
    }
    const ts = isoDT(now());
    const p = { id: db.seq++, user_id: u.id, menu_id: m.id, day: m.day, status: 'active', pickup_code: newCode(db, 'V'), created_at: ts, picked_up_at: null };
    db.preorders.push(p);
    return preorderDict(p);
  });
  on('PATCH', '/api/preorders/(\\d+)', ({ params, body }) => {
    const u = need('guest');
    const p = ownPreorder(u, params[0]);
    if (p.status !== 'active') throw err('Diese Vorbestellung kann nicht mehr geändert werden.', 409);
    ensureOpen(p.day, 'Ändern');
    const m = loadMenu(body.menu_id);
    if (m.day !== p.day) throw err('Du kannst nur zu einem Menü am selben Tag wechseln.');
    p.menu_id = m.id;
    return preorderDict(p);
  });
  on('DELETE', '/api/preorders/(\\d+)', ({ params }) => {
    const u = need('guest');
    const p = ownPreorder(u, params[0]);
    if (p.status !== 'active') throw err('Diese Vorbestellung kann nicht mehr storniert werden.', 409);
    ensureOpen(p.day, 'Stornieren');
    p.status = 'cancelled';
    return { ok: true };
  });

  // US-12 / US-06 Reste retten
  const loadOffer = (id) => { const o = db.offers.find((x) => x.id === Number(id)); if (!o) throw err('Angebot nicht gefunden.', 404); return o; };
  on('GET', '/api/rescue-offers', ({ query }) => {
    need();
    const day = query.get('day') && validDay(query.get('day')) ? query.get('day') : today();
    return { day, offers: db.offers.filter((o) => o.day === day).map(offerDict) };
  });
  on('POST', '/api/rescue-offers', ({ body }) => {
    const u = need('kitchen');
    const m = loadMenu(body.menu_id);
    if (m.day !== today()) throw err('Restportionen können nur für Menüs von heute freigegeben werden.');
    const portions = intIn(body.portions, 'Anzahl Portionen', 1, 500);
    const discount = intIn(body.discount_pct, 'Rabatt (%)', 1, 90);
    if (!validTime(body.pickup_from)) throw err('Abholzeit von ist ungültig (erwartet HH:MM).');
    if (!validTime(body.pickup_until)) throw err('Abholzeit bis ist ungültig (erwartet HH:MM).');
    if (body.pickup_until <= body.pickup_from) throw err('Das Ende der Abholzeit muss nach dem Beginn liegen.');
    if (body.pickup_until <= hhmm(now())) throw err('Das Ende der Abholzeit liegt bereits in der Vergangenheit.');
    if (db.offers.some((o) => o.menu_id === m.id)) throw err('Für dieses Menü wurden bereits Restportionen freigegeben – passe dort die Anzahl an.', 409);
    const o = { id: db.seq++, menu_id: m.id, day: m.day, portions, discount_pct: discount, price_cents: rescuePrice(m.price_cents, discount),
      pickup_from: body.pickup_from, pickup_until: body.pickup_until, created_by: u.id };
    db.offers.push(o);
    return offerDict(o);
  });
  on('PATCH', '/api/rescue-offers/(\\d+)', ({ params, body }) => {
    need('kitchen');
    const o = loadOffer(params[0]);
    const portions = intIn(body.portions, 'Anzahl Portionen', 0, 500);
    const reserved = reservedCount(o.id);
    if (portions < reserved) throw err(`Es sind bereits ${reserved} Portionen reserviert – weniger geht nicht.`, 409);
    o.portions = portions;
    return offerDict(o);
  });
  on('POST', '/api/rescue-offers/(\\d+)/reserve', ({ params }) => {
    const u = need('guest');
    const o = loadOffer(params[0]);
    if (!offerOpen(o)) throw err('Die Abholzeit für dieses Angebot ist vorbei.', 409);
    if (reservedCount(o.id) >= o.portions) throw err('Leider schon vergriffen – alle Portionen sind reserviert.', 409);
    if (db.reservations.some((r) => r.offer_id === o.id && r.user_id === u.id && r.status !== 'cancelled')) {
      throw err('Du hast für dieses Angebot bereits eine Portion reserviert.', 409);
    }
    const r = { id: db.seq++, offer_id: o.id, user_id: u.id, status: 'active', pickup_code: newCode(db, 'R'), created_at: isoDT(now()), picked_up_at: null };
    db.reservations.push(r);
    return { id: r.id, pickup_code: r.pickup_code, status: r.status, offer: offerDict(o) };
  });
  on('GET', '/api/rescue-reservations/mine', () => {
    const u = need('guest');
    return { reservations: db.reservations.filter((r) => r.user_id === u.id && r.status !== 'cancelled')
      .map((r) => ({ r, o: db.offers.find((x) => x.id === r.offer_id) })).filter(({ o }) => o.day >= today())
      .map(({ r, o }) => ({ id: r.id, pickup_code: r.pickup_code, status: r.status, picked_up_at: r.picked_up_at, offer: offerDict(o) })) };
  });
  on('DELETE', '/api/rescue-reservations/(\\d+)', ({ params }) => {
    const u = need('guest');
    const r = db.reservations.find((x) => x.id === Number(params[0]) && x.user_id === u.id);
    if (!r) throw err('Reservation nicht gefunden.', 404);
    if (r.status !== 'active') throw err('Diese Reservation kann nicht mehr storniert werden.', 409);
    r.status = 'cancelled';
    return { ok: true };
  });

  // US-11 / US-14 Küche
  on('GET', '/api/kitchen/summary', ({ query }) => {
    need('kitchen');
    const day = query.get('day') && validDay(query.get('day')) ? query.get('day') : today();
    const menus = db.menus.filter((m) => m.day === day).map((m) => ({
      id: m.id, name: m.name,
      preorders: db.preorders.filter((p) => p.menu_id === m.id && p.status !== 'cancelled').length,
      ...issuedCounts(m.id),
    }));
    return { day, cutoff: CUTOFF, final: !orderingOpen(day), as_of: hhmm(now()), menus,
      total_preorders: menus.reduce((a, m) => a + m.preorders, 0) };
  });
  on('GET', '/api/kitchen/tally', ({ query }) => {
    need('kitchen');
    const day = query.get('day') && validDay(query.get('day')) ? query.get('day') : today();
    return { day, entries: db.menus.filter((m) => m.day === day).map((m) => {
      const t = db.tallies[m.id];
      const c = issuedCounts(m.id);
      return { menu_id: m.id, menu_name: m.name, produced: t ? t.produced : null, issued: t ? t.issued : null,
        wasted: t ? t.wasted : null, saved: !!t, app_issued: c.preorders_picked_up + c.rescued_picked_up };
    }) };
  });
  on('PUT', '/api/kitchen/tally', ({ body }) => {
    need('kitchen');
    if (!validDay(body.day)) throw err('Tag ist ungültig (erwartet JJJJ-MM-TT).');
    if (body.day > today()) throw err('Die Tageserfassung ist erst am betreffenden Tag möglich.');
    const entries = body.entries || [];
    if (!entries.length) throw err('Keine Werte übermittelt.');
    const rows = entries.map((e) => {
      const m = menuById(e.menu_id);
      if (!m || m.day !== body.day) throw err('Unbekanntes Menü in der Erfassung.');
      const num = (v, f) => {
        const n = Number(v);
        if (String(v ?? '').trim() === '' || !Number.isInteger(n)) throw err(`${m.name}: «${f}» muss eine ganze Zahl sein.`);
        if (n < 0) throw err(`${m.name}: «${f}» darf nicht negativ sein.`);
        return n;
      };
      const produced = num(e.produced, 'Produziert'); const issued = num(e.issued, 'Ausgegeben'); const wasted = num(e.wasted, 'Entsorgt');
      if (issued + wasted > produced) throw err(`${m.name}: Ausgegeben + Entsorgt (${issued + wasted}) ist grösser als Produziert (${produced}).`);
      return [m.id, { produced, issued, wasted }];
    });
    rows.forEach(([id, t]) => { db.tallies[id] = t; });
    return { ok: true, saved: rows.length };
  });

  // US-13 Kasse
  on('GET', '/api/pickup/([^/]+)', ({ params }) => { need('cashier', 'kitchen'); return evaluate(findCode(decodeURIComponent(params[0]))); });
  on('POST', '/api/pickup/([^/]+)/confirm', ({ params }) => {
    need('cashier', 'kitchen');
    const f = findCode(decodeURIComponent(params[0]));
    const result = evaluate(f);
    if (!result.valid) throw err(result.problems[0], 409);
    f.row.status = 'picked_up';
    f.row.picked_up_at = isoDT(now());
    result.status = 'picked_up';
    return result;
  });

  // ------------------------------------------------------------------ Schnittstelle für app.js
  window.RR_MOCK = async function (path, { method = 'GET', body } = {}) {
    const url = new URL(path, 'http://demo.local');
    const route = routes.find((r) => r.method === method && r.re.test(url.pathname));
    if (!route) throw err('Diese Funktion gibt es in der Demo nicht.', 404);
    ensureCurrentWeekMenus();
    const snapshot = JSON.stringify(db);
    try {
      const result = route.handler({ params: url.pathname.match(route.re).slice(1), query: url.searchParams, body: body || {} });
      if (method !== 'GET') save();
      return clone(result);
    } catch (e) {
      db = JSON.parse(snapshot);   // bei Fehler nichts halb speichern (wie eine DB-Transaktion)
      throw e;
    }
  };

  /** QR-Code als Bild (Bibliothek qrcode-generator), sonst Ersatzgrafik mit dem Code als Text. */
  window.RR_QR = function (code) {
    if (window.qrcode) {
      const qr = window.qrcode(0, 'M');
      qr.addData(code);
      qr.make();
      return qr.createDataURL(8, 2);
    }
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 180"><rect width="180" height="180" fill="#fff" stroke="#ccc"/><text x="90" y="96" font-family="monospace" font-size="20" text-anchor="middle" fill="#1e2b24">${code}</text></svg>`;
    return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
  };
}());
