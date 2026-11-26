// ResteRetter – Frontend (Single-Page-App ohne Build-Schritt).
// Jede View ist eine Funktion view…(main, query); die zugehörige User Story steht im Kommentar.

const main = document.getElementById('main');
const state = { user: null, allergens: {}, demo: false, clockOffsetMs: 0, cleanup: [] };

// ------------------------------------------------------------------ Hilfsfunktionen

/** Kleiner DOM-Builder: h('button', {class: 'btn', onClick}, 'Text'). Kein innerHTML -> kein XSS. */
function h(tag, props = {}, ...children) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(props || {})) {
    if (value == null || value === false) continue;
    if (key === 'class') el.className = value;
    else if (key.startsWith('on') && typeof value === 'function') el.addEventListener(key.slice(2).toLowerCase(), value);
    else el.setAttribute(key, value === true ? '' : value);
  }
  for (const child of children.flat(Infinity)) {
    if (child == null || child === false) continue;
    el.append(child instanceof Node ? child : String(child));
  }
  return el;
}

/** Ersetzt den Inhalt eines Elements; null/false (optionale Abschnitte) werden ignoriert. */
function setView(el, ...children) {
  el.replaceChildren(...children.flat(Infinity).filter((c) => c != null && c !== false));
}

async function api(path, { method = 'GET', body } = {}) {
  if (window.RR_MOCK) {   // Offline-Demo (demo/): dieselbe API, aber im Browser statt auf dem Server
    try { return await window.RR_MOCK(path, { method, body }); } catch (err) {
      if (err.status === 401 && state.user) { state.user = null; go('/login'); }
      throw err;
    }
  }
  const res = await fetch(path, {
    method,
    credentials: 'same-origin',
    headers: body ? { 'Content-Type': 'application/json' } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    if (res.status === 401 && state.user) { state.user = null; go('/login'); }
    throw new Error(data.error || `Unerwarteter Fehler (${res.status})`);
  }
  return data;
}

const chf = (cents) => `CHF ${(cents / 100).toFixed(2)}`;
const parseDay = (iso) => { const [y, m, d] = iso.split('-').map(Number); return new Date(y, m - 1, d); };
const fmtDay = (iso) => parseDay(iso).toLocaleDateString('de-CH', { weekday: 'long', day: 'numeric', month: 'long' });
const fmtShort = (iso) => parseDay(iso).toLocaleDateString('de-CH', { weekday: 'short', day: '2-digit', month: '2-digit' });
const fmtTime = (isoDateTime) => isoDateTime.slice(11, 16);
const rescuePrice = (cents, pct) => Math.round(cents * (100 - pct) / 100 / 10) * 10; // wie app/rules.py

let toastTimer;
function toast(message, kind = 'ok') {
  const el = document.getElementById('toast');
  el.textContent = message;
  el.className = `show ${kind}`;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.className = ''; }, kind === 'error' ? 6000 : 3500);
}

/**
 * Eigene Sicherheitsabfrage statt window.confirm().
 * Grund (Bug B-05): Manche Browser – z.B. eingebettete Browser oder mit «Dialoge blockieren» – unterdrücken
 * confirm() still und liefern immer «Nein». Dann passierte beim Stornieren einfach nichts.
 * Liefert ein Promise<boolean>: true = bestätigt.
 */
function confirmDialog(message, { confirmLabel = 'Ja', cancelLabel = 'Abbrechen', danger = true } = {}) {
  return new Promise((resolve) => {
    const previousFocus = document.activeElement;
    const close = (result) => {
      overlay.remove();
      document.removeEventListener('keydown', onKey);
      previousFocus?.focus?.();
      resolve(result);
    };
    const onKey = (e) => { if (e.key === 'Escape') close(false); };
    const yes = h('button', { class: `btn ${danger ? 'danger-solid' : 'primary'}`, onClick: () => close(true) }, confirmLabel);
    const no = h('button', { class: 'btn ghost', onClick: () => close(false) }, cancelLabel);
    const overlay = h('div', { class: 'modal-overlay', onClick: (e) => { if (e.target === overlay) close(false); } },
      h('div', { class: 'modal', role: 'alertdialog', 'aria-modal': 'true', 'aria-labelledby': 'modal-msg' },
        h('p', { id: 'modal-msg' }, message),
        h('div', { class: 'modal-actions' }, no, yes)));
    document.addEventListener('keydown', onKey);
    document.body.append(overlay);
    no.focus();   // sichere Wahl vorausgewählt: Enter bricht ab
  });
}

/** Führt eine Aktion aus, sperrt den Button währenddessen und zeigt Fehler als Toast. */
async function act(button, fn) {
  if (button) button.disabled = true;
  try { return await fn(); } catch (err) { toast(err.message, 'error'); } finally { if (button) button.disabled = false; }
}

function every(ms, fn) {
  const id = setInterval(fn, ms);
  state.cleanup.push(() => clearInterval(id));
}

const pill = (text, kind = '') => h('span', { class: `pill ${kind}` }, text);
const allergenChips = (codes) => codes.length
  ? h('div', { class: 'chips', 'aria-label': 'Allergene' }, codes.map((c) => h('span', { class: 'chip' }, state.allergens[c] || c)))
  : h('div', { class: 'chips' }, h('span', { class: 'chip chip-none' }, 'ohne deklarationspflichtige Allergene'));
const empty = (title, text, ...actions) => h('div', { class: 'empty' }, h('h2', {}, title), h('p', {}, text), actions);
const qrImage = (code, dim = false) => h('img', { class: `qr${dim ? ' dim' : ''}`, src: window.RR_QR ? window.RR_QR(code) : `/api/codes/${encodeURIComponent(code)}.svg`, alt: `QR-Code ${code}`, width: 180, height: 180 });

// ------------------------------------------------------------------ Routing

const ROUTES = {
  '/login': { view: viewLogin, roles: null },
  '/': { view: viewMenuplan, roles: ['guest'] },
  '/retten': { view: viewRescue, roles: ['guest'] },
  '/codes': { view: viewCodes, roles: ['guest'] },
  '/kueche': { view: viewKitchenDashboard, roles: ['kitchen'] },
  '/kueche/menues': { view: viewKitchenMenus, roles: ['kitchen'] },
  '/kueche/reste': { view: viewKitchenRescue, roles: ['kitchen'] },
  '/kueche/erfassung': { view: viewKitchenTally, roles: ['kitchen'] },
  '/kasse': { view: viewCashier, roles: ['cashier', 'kitchen'] },
};
const NAV = {
  guest: [['/', 'Menüplan'], ['/retten', 'Essen retten'], ['/codes', 'Meine Codes']],
  kitchen: [['/kueche', 'Übersicht'], ['/kueche/menues', 'Menüplan'], ['/kueche/reste', 'Reste freigeben'],
    ['/kueche/erfassung', 'Tageserfassung'], ['/kasse', 'Kasse']],
  cashier: [['/kasse', 'Kasse']],
};
const HOME = { guest: '/', kitchen: '/kueche', cashier: '/kasse' };
const ROLE_LABEL = { guest: 'Gast', kitchen: 'Küche', cashier: 'Kasse' };

function parseHash() {
  const [path, qs] = (location.hash.slice(1) || '/').split('?');
  return { path: path || '/', query: new URLSearchParams(qs || '') };
}

function go(path, params) {
  const qs = params ? `?${new URLSearchParams(params)}` : '';
  const target = `#${path}${qs}`;
  if (location.hash === target) render(); else location.hash = target;
}

async function render() {
  state.cleanup.forEach((fn) => fn());
  state.cleanup = [];
  const { path, query } = parseHash();
  if (!state.user && path !== '/login') return go('/login');
  if (state.user) {
    const route = ROUTES[path];
    if (!route || !route.roles || !route.roles.includes(state.user.role)) return go(HOME[state.user.role]);
  }
  renderChrome(path);
  setView(main,h('p', { class: 'muted loading' }, 'Lade …'));
  try {
    await ROUTES[path].view(main, query);
  } catch (err) {
    setView(main,h('div', { class: 'notice error' }, err.message));
  }
}

function renderChrome(path) {
  const nav = document.getElementById('nav');
  const userbox = document.getElementById('userbox');
  if (!state.user) { nav.replaceChildren(); userbox.replaceChildren(); return; }
  nav.replaceChildren(h('div', { class: 'nav-inner' }, NAV[state.user.role].map(([href, label]) =>
    h('a', { href: `#${href}`, class: href === path ? 'active' : null, 'aria-current': href === path ? 'page' : null }, label))));
  userbox.replaceChildren(
    h('span', { class: 'who' }, h('strong', {}, state.user.name), h('small', {}, `${ROLE_LABEL[state.user.role]} · ${state.user.canteen.name}`)),
    h('button', {
      class: 'btn ghost small', onClick: async () => {
        await api('/api/auth/logout', { method: 'POST' });
        state.user = null; go('/login');
      },
    }, 'Abmelden'));
}

// ------------------------------------------------------------------ Demo-Leiste (nur Demo-Modus)

async function renderDemoBar() {
  const bar = document.getElementById('demo-bar');
  if (!state.demo) { bar.hidden = true; return; }
  const clock = await api('/api/demo/clock');
  // Differenz zur Serverzeit (Schweizer Zeit inkl. Demo-Versatz) – gleicht auch abweichende Geräteuhren aus
  state.clockOffsetMs = new Date(clock.now) - Date.now();
  const timeLabel = h('strong', {});
  const updateTime = () => {
    const t = new Date(Date.now() + state.clockOffsetMs);
    timeLabel.textContent = t.toLocaleString('de-CH', { weekday: 'short', day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });
  };
  updateTime();
  const setTime = (body) => async (e) => act(e.currentTarget, async () => {
    await api('/api/demo/clock', { method: 'POST', body });
    await renderDemoBar(); render();
  });
  bar.replaceChildren(h('div', { class: 'demo-inner' },
    h('span', {}, state.staticDemo ? 'Offline-Demo (Daten nur in diesem Browser) · Zeit: ' : 'Demo-Modus · Simulierte Zeit: ',
      timeLabel, clock.offset_s ? ' (verstellt)' : ''),
    h('span', { class: 'demo-actions' },
      ['09:55', '10:05', '13:35', '15:30'].map((t) => h('button', { class: 'btn tiny', onClick: setTime({ time: t }) }, t)),
      h('button', { class: 'btn tiny', onClick: setTime({ reset: true }) }, 'Echtzeit'),
      h('button', {
        class: 'btn tiny warn', onClick: async (e) => {
          const btn = e.currentTarget;
          if (!await confirmDialog('Alle Daten löschen und frische Demo-Daten anlegen?', { confirmLabel: 'Zurücksetzen' })) return;
          await act(btn, async () => {
            await api('/api/demo/reset', { method: 'POST' });
            state.user = null; await renderDemoBar(); go('/login'); toast('Demo-Daten zurückgesetzt');
          });
        },
      }, 'Daten zurücksetzen'))));
  bar.hidden = false;
  clearInterval(renderDemoBar.timer);
  renderDemoBar.timer = setInterval(updateTime, 15000);
}

// ------------------------------------------------------------------ US-05 Login per Firmen-E-Mail

async function viewLogin(main, query) {
  const result = h('div', { 'aria-live': 'polite' });
  const input = h('input', { type: 'email', id: 'email', required: true, autocomplete: 'email', placeholder: 'vorname.nachname@firma.ch' });
  const submit = h('button', { class: 'btn primary block', type: 'submit' }, 'Anmelde-Link senden');
  const form = h('form', {
    class: 'stack', onSubmit: (e) => {
      e.preventDefault();
      act(submit, async () => {
        const data = await api('/api/auth/request-link', { method: 'POST', body: { email: input.value } });
        // Offline-Demo: kein echter Link, sondern ein Token, das direkt eingelöst wird
        const openToken = async (e) => act(e.currentTarget, async () => {
          await api('/api/auth/verify', { method: 'POST', body: { token: data.demo_token } });
          state.user = (await api('/api/auth/me')).user;
          go(HOME[state.user.role]);
        });
        result.replaceChildren(h('div', { class: 'notice ok' }, h('p', {}, data.message),
          data.demo_link ? h('a', { class: 'btn primary', href: data.demo_link }, 'Demo: Link aus der E-Mail öffnen')
            : data.demo_token ? h('button', { class: 'btn primary', type: 'button', onClick: openToken }, 'Demo: Link aus der E-Mail öffnen') : null));
      });
    },
  }, h('label', { for: 'email' }, 'Firmen-E-Mail'), input, submit);

  setView(main,h('section', { class: 'login' },
    h('div', { class: 'card login-card' },
      h('img', { class: 'login-logo', src: '/static/logo.png', width: 88, height: 88, alt: 'ResteRetter Logo' }),
      h('h1', {}, 'Vorbestellen statt wegwerfen'),
      h('p', { class: 'muted' }, 'Melde dich mit deiner Firmen-E-Mail an. Du bekommst einen Link per E-Mail – ganz ohne Passwort.'),
      query.get('fehler') === 'link' ? h('div', { class: 'notice error' }, 'Der Anmelde-Link ist ungültig, abgelaufen oder wurde schon verwendet. Fordere einen neuen an.') : null,
      form, result),
    state.demo ? h('div', { class: 'card demo-accounts' },
      h('h2', {}, 'Demo-Konten'),
      h('p', { class: 'muted' }, 'Jede Adresse @muster-ag.ch funktioniert als Gast.'),
      [['anna.muster@muster-ag.ch', 'Gast'], ['kueche@muster-ag.ch', 'Küche'], ['kasse@muster-ag.ch', 'Kasse']].map(([mail, role]) =>
        h('button', { class: 'btn ghost block', type: 'button', onClick: () => { input.value = mail; input.focus(); } },
          h('span', { class: 'pill' }, role), ' ', mail))) : null));
  input.focus();
}

// ------------------------------------------------------------------ US-01/02/03 Menüplan & Vorbestellen

async function viewMenuplan(main, query) {
  const week = query.get('woche');
  const plan = await api(`/api/menus${week ? `?week=${week}` : ''}`);
  const { preorders } = await api(`/api/preorders/mine?from=${plan.week_start}`);
  const orderByDay = Object.fromEntries(preorders.map((p) => [p.day, p]));

  const reload = () => go('/', { woche: plan.week_start });
  const orderButton = (day, menu) => {
    const order = orderByDay[day.date];
    if (order && order.menu.id === menu.id) {
      return h('div', { class: 'actions' },
        pill(order.status === 'picked_up' ? '✓ Abgeholt' : '✓ Vorbestellt', 'ok'),
        order.status === 'active' ? h('a', { class: 'btn ghost small', href: '#/codes' }, 'Abhol-Code') : null,
        day.ordering_open && order.status === 'active' ? h('button', {
          class: 'btn danger small', onClick: async (e) => {
            const btn = e.currentTarget;
            if (!await confirmDialog(`Vorbestellung «${menu.name}» stornieren?`, { confirmLabel: 'Stornieren' })) return;
            act(btn, async () => {
              await api(`/api/preorders/${order.id}`, { method: 'DELETE' });
              toast('Vorbestellung storniert'); reload();
            });
          },
        }, 'Stornieren') : null);
    }
    if (!day.ordering_open) return null;
    if (order && order.status === 'active') {
      return h('button', {
        class: 'btn ghost small', onClick: (e) => act(e.currentTarget, async () => {
          await api(`/api/preorders/${order.id}`, { method: 'PATCH', body: { menu_id: menu.id } });
          toast(`Geändert auf «${menu.name}»`); reload();
        }),
      }, 'Stattdessen wählen');
    }
    if (order) return null;
    return h('button', {
      class: 'btn primary small', onClick: (e) => act(e.currentTarget, async () => {
        const created = await api('/api/preorders', { method: 'POST', body: { menu_id: menu.id } });
        toast(`Vorbestellt! Abhol-Code ${created.pickup_code}`); reload();
      }),
    }, 'Vorbestellen');
  };

  setView(main,
    h('div', { class: 'page-head' },
      h('div', {}, h('h1', {}, 'Menüplan'), h('p', { class: 'muted' }, `Vorbestellen bis ${state.user.canteen.order_cutoff} Uhr am jeweiligen Tag.`)),
      weekNav(plan, (w) => go('/', { woche: w }))),
    h('div', { class: 'days' }, plan.days.map((day) => h('section', { class: `card day${day.date === plan.today ? ' today' : ''}` },
      h('header', { class: 'day-head' },
        h('h2', {}, fmtDay(day.date), day.date === plan.today ? pill('Heute', 'brand') : null),
        day.date < plan.today ? pill('vergangen', 'muted')
          : day.ordering_open ? pill(`offen bis ${fmtTime(day.cutoff)}`, 'ok') : pill('Bestellschluss vorbei', 'warn')),
      day.menus.length === 0
        ? h('p', { class: 'muted' }, 'Für diesen Tag ist noch kein Menü publiziert.')
        : h('ul', { class: 'menu-list' }, day.menus.map((m) => h('li', { class: `menu-item${orderByDay[day.date]?.menu.id === m.id ? ' chosen' : ''}` },
          h('div', { class: 'menu-main' },
            h('div', { class: 'menu-title' }, h('strong', {}, m.name), h('span', { class: 'price' }, chf(m.price_cents))),
            h('p', {}, m.description),
            allergenChips(m.allergens)),
          orderButton(day, m))))))));
}

function weekNav(plan, onChange) {
  const start = parseDay(plan.week_start);
  const end = new Date(start); end.setDate(start.getDate() + 4);
  const fmt = (d) => d.toLocaleDateString('de-CH', { day: 'numeric', month: 'short' });
  return h('div', { class: 'week-nav' },
    h('button', { class: 'btn ghost small', onClick: () => onChange(plan.prev_week), 'aria-label': 'Vorherige Woche' }, '‹'),
    h('span', {}, h('strong', {}, `KW ${plan.iso_week}`), ` · ${fmt(start)} – ${fmt(end)}`),
    h('button', { class: 'btn ghost small', onClick: () => onChange(plan.next_week), 'aria-label': 'Nächste Woche' }, '›'),
    h('button', { class: 'btn ghost small', onClick: () => onChange(plan.today) }, 'Heute'));
}

// ------------------------------------------------------------------ US-04 Meine Abhol-Codes

async function viewCodes(main) {
  const [{ preorders }, { reservations }] = await Promise.all([
    api('/api/preorders/mine'), api('/api/rescue-reservations/mine')]);
  const tickets = [
    ...reservations.map((r) => ({ code: r.pickup_code, status: r.status, day: r.offer.day, kind: 'Gerettete Portion',
      title: r.offer.menu.name, info: `Abholung ${r.offer.pickup_from}–${r.offer.pickup_until} Uhr · ${chf(r.offer.price_cents)}` })),
    ...preorders.map((p) => ({ code: p.pickup_code, status: p.status, day: p.day, kind: 'Vorbestellung',
      title: p.menu.name, info: chf(p.menu.price_cents) })),
  ].sort((a, b) => a.day.localeCompare(b.day));

  if (!tickets.length) {
    setView(main,empty('Noch keine Abhol-Codes', 'Bestelle ein Menü vor oder rette eine Portion – dein Code erscheint dann hier.',
      h('a', { class: 'btn primary', href: '#/' }, 'Zum Menüplan'), ' ', h('a', { class: 'btn ghost', href: '#/retten' }, 'Essen retten')));
    return;
  }
  setView(main,
    h('div', { class: 'page-head' }, h('div', {}, h('h1', {}, 'Meine Abhol-Codes'),
      h('p', { class: 'muted' }, 'Zeige den QR-Code an der Ausgabe – ohne Anstehen an der Kasse.'))),
    h('div', { class: 'tickets' }, tickets.map((t) => h('article', { class: `card ticket${t.status === 'picked_up' ? ' used' : ''}` },
      h('div', { class: 'ticket-head' }, pill(t.kind, t.kind === 'Vorbestellung' ? 'brand' : 'rescue'), h('span', { class: 'muted' }, fmtShort(t.day))),
      qrImage(t.code, t.status === 'picked_up'),
      h('div', { class: 'code' }, t.code),
      h('strong', {}, t.title),
      h('p', { class: 'muted' }, t.info),
      t.status === 'picked_up' ? pill('✓ Abgeholt', 'ok') : null))));
}

// ------------------------------------------------------------------ US-06 Essen retten

async function viewRescue(main) {
  const { offers } = await api('/api/rescue-offers');
  const visible = offers.filter((o) => o.my_reservation || o.open);
  every(30000, () => { if (!document.hidden) render(); });

  const card = (o) => {
    const mine = o.my_reservation;
    let action;
    if (mine) {
      action = h('div', { class: 'reserved-box' },
        qrImage(mine.pickup_code, mine.status === 'picked_up'),
        h('div', { class: 'code' }, mine.pickup_code),
        mine.status === 'picked_up' ? pill('✓ Abgeholt', 'ok') : h('p', {}, `Bitte zwischen ${o.pickup_from} und ${o.pickup_until} Uhr abholen.`),
        mine.status === 'active' && o.open ? h('button', {
          class: 'btn danger small', onClick: async (e) => {
            const btn = e.currentTarget;
            if (!await confirmDialog('Reservation stornieren? Die Portion wird wieder für andere freigegeben.', { confirmLabel: 'Stornieren' })) return;
            act(btn, async () => {
              await api(`/api/rescue-reservations/${mine.id}`, { method: 'DELETE' });
              toast('Reservation storniert'); render();
            });
          },
        }, 'Stornieren') : null);
    } else if (o.available > 0) {
      action = h('button', {
        class: 'btn rescue block', onClick: (e) => act(e.currentTarget, async () => {
          const r = await api(`/api/rescue-offers/${o.id}/reserve`, { method: 'POST' });
          toast(`Gerettet! Abhol-Code ${r.pickup_code}`); render();
        }),
      }, `Für ${chf(o.price_cents)} reservieren`);
    } else {
      action = h('button', { class: 'btn block', disabled: true }, 'Leider vergriffen');
    }
    return h('article', { class: `card offer${o.available === 0 && !mine ? ' soldout' : ''}` },
      h('div', { class: 'offer-head' }, h('strong', {}, o.menu.name), pill(`−${o.discount_pct}%`, 'rescue')),
      h('p', { class: 'muted' }, o.menu.description),
      h('div', { class: 'offer-price' }, h('s', {}, chf(o.menu.price_cents)), h('span', { class: 'price big' }, chf(o.price_cents))),
      h('div', { class: 'offer-meta' },
        h('span', {}, `Noch ${o.available} von ${o.portions} Portionen`),
        h('span', {}, `Abholung ${o.pickup_from}–${o.pickup_until} Uhr`)),
      h('div', { class: 'meter' }, h('span', { style: `width:${o.portions ? (100 * o.available / o.portions) : 0}%` })),
      action);
  };

  setView(main,
    h('div', { class: 'page-head' }, h('div', {}, h('h1', {}, 'Essen retten'),
      h('p', { class: 'muted' }, 'Übrig gebliebene Portionen von heute – günstiger und gegen Food Waste.'))),
    visible.length
      ? h('div', { class: 'offers' }, visible.map(card))
      : empty('Gerade keine Restportionen', 'Die Küche gibt übrig gebliebene Portionen meist nach dem Mittagsservice (ca. 13:30 Uhr) frei. Schau dann wieder vorbei.'));
}

// ------------------------------------------------------------------ US-11 Küche: Übersicht Vorbestellungen

async function viewKitchenDashboard(main, query) {
  const day = query.get('tag');
  const s = await api(`/api/kitchen/summary${day ? `?day=${day}` : ''}`);
  const { offers } = await api(`/api/rescue-offers?day=${s.day}`);
  every(30000, () => { if (!document.hidden) render(); });
  const max = Math.max(1, ...s.menus.map((m) => m.preorders));

  setView(main,
    h('div', { class: 'page-head' },
      h('div', {}, h('h1', {}, 'Vorbestellungen'), h('p', { class: 'muted' }, fmtDay(s.day))),
      dayPicker(s.day, (d) => go('/kueche', { tag: d }))),
    h('div', { class: `notice ${s.final ? 'ok' : 'info'}` }, s.final
      ? `Bestellschluss ${s.cutoff} Uhr ist vorbei – die Zahlen sind final. Jetzt Produktionsmenge festlegen.`
      : `Bestellungen laufen noch bis ${s.cutoff} Uhr (Stand ${s.as_of} Uhr, aktualisiert sich automatisch).`),
    h('div', { class: 'stats' },
      stat(s.total_preorders, 'Vorbestellungen total'),
      stat(s.menus.reduce((a, m) => a + m.preorders_picked_up, 0), 'davon abgeholt'),
      stat(offers.reduce((a, o) => a + o.reserved, 0), 'Portionen gerettet')),
    s.menus.length === 0
      ? empty('Kein Menü an diesem Tag', 'Erfasse zuerst Menüs im Menüplan.', h('a', { class: 'btn primary', href: '#/kueche/menues' }, 'Zum Menüplan'))
      : h('div', { class: 'card' }, h('table', { class: 'table' },
        h('thead', {}, h('tr', {}, h('th', {}, 'Menü'), h('th', { class: 'num' }, 'Vorbestellt'), h('th', { class: 'num' }, 'Abgeholt'), h('th', { class: 'bar-col' }, ''))),
        h('tbody', {}, s.menus.map((m) => h('tr', {},
          h('td', {}, m.name),
          h('td', { class: 'num big' }, m.preorders),
          h('td', { class: 'num' }, m.preorders_picked_up),
          h('td', { class: 'bar-col' }, h('div', { class: 'bar' }, h('span', { style: `width:${100 * m.preorders / max}%` })))))))),
    offers.length ? h('div', { class: 'card' }, h('h2', {}, 'Freigegebene Restportionen'),
      h('ul', { class: 'plain' }, offers.map((o) => h('li', {}, h('strong', {}, o.menu.name), ` – ${o.reserved} von ${o.portions} reserviert, Abholung ${o.pickup_from}–${o.pickup_until}`)))) : null);
}

const stat = (value, label) => h('div', { class: 'card stat' }, h('span', { class: 'stat-value' }, value), h('span', { class: 'muted' }, label));
const dayPicker = (value, onChange, max) => h('label', { class: 'day-picker' }, 'Tag ',
  h('input', { type: 'date', value, max, onChange: (e) => e.target.value && onChange(e.target.value) }));

// ------------------------------------------------------------------ US-10 Küche: Menüs erfassen & kopieren

async function viewKitchenMenus(main, query) {
  const plan = await api(`/api/menus${query.get('woche') ? `?week=${query.get('woche')}` : ''}`);
  const reload = () => go('/kueche/menues', { woche: plan.week_start });
  const formSlot = h('div', {});

  const showForm = (menu = null) => {
    const firstOpenDay = plan.days.find((d) => d.date >= plan.today)?.date;
    const f = {
      day: h('select', { id: 'f-day', required: true }, plan.days.map((d) =>
        h('option', { value: d.date, disabled: d.date < plan.today, selected: (menu ? menu.day : firstOpenDay) === d.date }, fmtDay(d.date)))),
      name: h('input', { id: 'f-name', required: true, maxlength: 80, value: menu?.name ?? '', placeholder: 'z.B. Menü Vegi' }),
      description: h('textarea', { id: 'f-desc', rows: 2, maxlength: 300, placeholder: 'Beilagen, Zubereitung …' }, menu?.description ?? ''),
      price: h('input', { id: 'f-price', type: 'number', min: 0, max: 100, step: '0.05', required: true, value: menu ? (menu.price_cents / 100).toFixed(2) : '' }),
    };
    const checks = Object.entries(state.allergens).map(([code, label]) =>
      h('label', { class: 'check' }, h('input', { type: 'checkbox', value: code, checked: menu?.allergens.includes(code) }), label));
    const submit = h('button', { class: 'btn primary', type: 'submit' }, menu ? 'Änderungen speichern' : 'Menü hinzufügen');
    formSlot.replaceChildren(h('form', {
      class: 'card form-grid', onSubmit: (e) => {
        e.preventDefault();
        const body = {
          day: f.day.value, name: f.name.value, description: f.description.value, price_chf: f.price.value,
          allergens: checks.map((c) => c.querySelector('input')).filter((i) => i.checked).map((i) => i.value),
        };
        act(submit, async () => {
          await api(menu ? `/api/menus/${menu.id}` : '/api/menus', { method: menu ? 'PUT' : 'POST', body });
          toast(menu ? 'Menü gespeichert' : 'Menü hinzugefügt'); reload();
        });
      },
    },
      h('h2', { class: 'span-2' }, menu ? `«${menu.name}» bearbeiten` : 'Neues Menü'),
      h('label', { for: 'f-day' }, 'Tag', f.day),
      h('label', { for: 'f-price' }, 'Preis (CHF)', f.price),
      h('label', { for: 'f-name', class: 'span-2' }, 'Name', f.name),
      h('label', { for: 'f-desc', class: 'span-2' }, 'Beschreibung', f.description),
      h('fieldset', { class: 'span-2' }, h('legend', {}, 'Allergene'), h('div', { class: 'check-grid' }, checks)),
      h('div', { class: 'span-2 actions' }, submit, menu ? h('button', { class: 'btn ghost', type: 'button', onClick: () => showForm() }, 'Abbrechen') : null)));
    if (menu) formSlot.scrollIntoView({ behavior: 'smooth' });
  };

  const copyBtn = h('button', {
    class: 'btn ghost', onClick: (e) => act(e.currentTarget, async () => {
      const r = await api('/api/menus/copy-week', { method: 'POST', body: { source_week: plan.prev_week, target_week: plan.week_start } });
      toast(r.copied ? `${r.copied} Menüs aus der Vorwoche übernommen${r.skipped ? ` (${r.skipped} übersprungen)` : ''}` : 'Nichts übernommen – Menüs existieren bereits oder Tage sind vorbei.', r.copied ? 'ok' : 'info');
      reload();
    }),
  }, '⧉ Menüs der Vorwoche übernehmen');

  setView(main,
    h('div', { class: 'page-head' },
      h('div', {}, h('h1', {}, 'Menüplan verwalten'), h('p', { class: 'muted' }, 'Menüs erfassen, bearbeiten und aus der Vorwoche übernehmen.')),
      weekNav(plan, (w) => go('/kueche/menues', { woche: w }))),
    h('div', { class: 'toolbar' }, copyBtn),
    formSlot,
    h('div', { class: 'days' }, plan.days.map((day) => h('section', { class: `card day${day.date === plan.today ? ' today' : ''}` },
      h('header', { class: 'day-head' }, h('h2', {}, fmtDay(day.date)), h('span', { class: 'muted' }, `${day.menus.length} Menüs`)),
      day.menus.length === 0 ? h('p', { class: 'muted' }, 'Noch keine Menüs.') : h('ul', { class: 'menu-list' }, day.menus.map((m) =>
        h('li', { class: 'menu-item' },
          h('div', { class: 'menu-main' },
            h('div', { class: 'menu-title' }, h('strong', {}, m.name), h('span', { class: 'price' }, chf(m.price_cents))),
            h('p', {}, m.description), allergenChips(m.allergens)),
          day.date >= plan.today ? h('div', { class: 'actions' },
            h('button', { class: 'btn ghost small', onClick: () => showForm(m) }, 'Bearbeiten'),
            h('button', {
              class: 'btn danger small', onClick: async (e) => {
                const btn = e.currentTarget;
                if (!await confirmDialog(`Menü «${m.name}» löschen?`, { confirmLabel: 'Löschen' })) return;
                act(btn, async () => { await api(`/api/menus/${m.id}`, { method: 'DELETE' }); toast('Menü gelöscht'); reload(); });
              },
            }, 'Löschen')) : null)))))));
  showForm();
}

// ------------------------------------------------------------------ US-12 Küche: Restportionen freigeben

async function viewKitchenRescue(main) {
  const [plan, { offers }] = await Promise.all([api('/api/menus'), api('/api/rescue-offers')]);
  const todayMenus = plan.days.find((d) => d.date === plan.today)?.menus ?? [];
  const offeredIds = new Set(offers.map((o) => o.menu.id));
  const free = todayMenus.filter((m) => !offeredIds.has(m.id));

  let formCard;
  if (!todayMenus.length) {
    formCard = empty('Heute keine Menüs', 'Restportionen können nur für Menüs des heutigen Tages freigegeben werden.');
  } else if (!free.length) {
    formCard = h('div', { class: 'notice info' }, 'Für alle heutigen Menüs sind bereits Restportionen freigegeben. Passe unten die Anzahl an.');
  } else {
    const menuSel = h('select', { id: 'r-menu' }, free.map((m) => h('option', { value: m.id }, `${m.name} (${chf(m.price_cents)})`)));
    const portions = h('input', { id: 'r-portions', type: 'number', min: 1, max: 500, value: 5, required: true });
    const discount = h('select', { id: 'r-discount' }, [30, 40, 50, 60, 70].map((p) => h('option', { value: p, selected: p === 50 }, `${p} %`)));
    const from = h('input', { id: 'r-from', type: 'time', value: '13:30', required: true });
    const until = h('input', { id: 'r-until', type: 'time', value: '15:00', required: true });
    const preview = h('strong', {});
    const updatePreview = () => {
      const m = free.find((x) => String(x.id) === menuSel.value);
      preview.textContent = `${chf(rescuePrice(m.price_cents, Number(discount.value)))} statt ${chf(m.price_cents)}`;
    };
    menuSel.addEventListener('change', updatePreview); discount.addEventListener('change', updatePreview); updatePreview();
    const submit = h('button', { class: 'btn rescue', type: 'submit' }, 'Portionen freigeben');
    formCard = h('form', {
      class: 'card form-grid', onSubmit: (e) => {
        e.preventDefault();
        act(submit, async () => {
          await api('/api/rescue-offers', {
            method: 'POST',
            body: { menu_id: Number(menuSel.value), portions: Number(portions.value), discount_pct: Number(discount.value), pickup_from: from.value, pickup_until: until.value },
          });
          toast('Restportionen freigegeben – Gäste sehen sie jetzt in der App'); render();
        });
      },
    },
      h('h2', { class: 'span-2' }, 'Übrig gebliebene Portionen melden'),
      h('label', { for: 'r-menu', class: 'span-2' }, 'Menü', menuSel),
      h('label', { for: 'r-portions' }, 'Anzahl Portionen', portions),
      h('label', { for: 'r-discount' }, 'Rabatt', discount),
      h('label', { for: 'r-from' }, 'Abholung ab', from),
      h('label', { for: 'r-until' }, 'Abholung bis', until),
      h('p', { class: 'span-2' }, 'Preis für Gäste: ', preview),
      h('div', { class: 'span-2 actions' }, submit));
  }

  setView(main,
    h('div', { class: 'page-head' }, h('div', {}, h('h1', {}, 'Reste freigeben'), h('p', { class: 'muted' }, fmtDay(plan.today)))),
    formCard,
    offers.length ? h('div', { class: 'card' }, h('h2', {}, 'Heute freigegeben'),
      h('table', { class: 'table' },
        h('thead', {}, h('tr', {}, h('th', {}, 'Menü'), h('th', {}, 'Preis'), h('th', {}, 'Abholung'), h('th', { class: 'num' }, 'Reserviert'), h('th', {}, 'Freigegeben'))),
        h('tbody', {}, offers.map((o) => {
          const input = h('input', { type: 'number', min: o.reserved, max: 500, value: o.portions, class: 'narrow', 'aria-label': `Portionen ${o.menu.name}` });
          return h('tr', {},
            h('td', {}, o.menu.name), h('td', {}, `${chf(o.price_cents)} (−${o.discount_pct}%)`),
            h('td', {}, `${o.pickup_from}–${o.pickup_until}`), h('td', { class: 'num' }, `${o.reserved}`),
            h('td', {}, h('div', { class: 'inline' }, input, h('button', {
              class: 'btn ghost small', onClick: (e) => act(e.currentTarget, async () => {
                await api(`/api/rescue-offers/${o.id}`, { method: 'PATCH', body: { portions: Number(input.value) } });
                toast('Anzahl angepasst'); render();
              }),
            }, 'Speichern'))));
        })))) : null);
}

// ------------------------------------------------------------------ US-14 Küche: Tageserfassung

async function viewKitchenTally(main, query) {
  const day = query.get('tag');
  const t = await api(`/api/kitchen/tally${day ? `?day=${day}` : ''}`);
  const todayIso = (await api('/api/menus')).today;
  const rows = t.entries.map((e) => {
    const inp = (field, fallback) => h('input', { type: 'number', min: 0, class: 'narrow', value: e[field] ?? fallback ?? '', 'aria-label': `${field} ${e.menu_name}`, required: true });
    const r = { e, produced: inp('produced'), issued: inp('issued', e.app_issued || ''), wasted: inp('wasted'), quote: h('span', { class: 'muted' }) };
    const update = () => {
      const p = Number(r.produced.value), w = Number(r.wasted.value);
      r.quote.textContent = p > 0 && r.wasted.value !== '' ? `${Math.round(100 * w / p)} %` : '–';
    };
    [r.produced, r.wasted].forEach((i) => i.addEventListener('input', update)); update();
    return r;
  });
  const submit = h('button', { class: 'btn primary', type: 'submit' }, 'Tageswerte speichern');

  setView(main,
    h('div', { class: 'page-head' },
      h('div', {}, h('h1', {}, 'Tageserfassung'), h('p', { class: 'muted' }, `${fmtDay(t.day)} – produzierte, ausgegebene und entsorgte Portionen`)),
      dayPicker(t.day, (d) => go('/kueche/erfassung', { tag: d }), todayIso)),
    rows.length === 0 ? empty('Kein Menü an diesem Tag', 'Für diesen Tag gibt es nichts zu erfassen.') : h('form', {
      class: 'card', onSubmit: (ev) => {
        ev.preventDefault();
        act(submit, async () => {
          await api('/api/kitchen/tally', {
            method: 'PUT',
            body: { day: t.day, entries: rows.map((r) => ({ menu_id: r.e.menu_id, produced: r.produced.value, issued: r.issued.value, wasted: r.wasted.value })) },
          });
          toast('Tageswerte gespeichert'); render();
        });
      },
    },
      h('table', { class: 'table' },
        h('thead', {}, h('tr', {}, h('th', {}, 'Menü'), h('th', {}, 'Produziert'), h('th', {}, 'Ausgegeben'), h('th', {}, 'Entsorgt'), h('th', {}, 'Waste-Quote'))),
        h('tbody', {}, rows.map((r) => h('tr', {},
          h('td', {}, r.e.menu_name, r.e.saved ? h('small', { class: 'muted block' }, '✓ gespeichert') : null),
          h('td', {}, r.produced),
          h('td', {}, r.issued, h('small', { class: 'muted block' }, `davon per App: ${r.e.app_issued}`)),
          h('td', {}, r.wasted),
          h('td', {}, r.quote))))),
      h('div', { class: 'actions' }, submit)));
}

// ------------------------------------------------------------------ US-13 Kasse: Codes scannen & abhaken

async function viewCashier(main) {
  const input = h('input', { id: 'code', class: 'code-input', autocomplete: 'off', autocapitalize: 'characters', spellcheck: 'false', placeholder: 'z.B. V-7K3PQA' });
  const result = h('div', { 'aria-live': 'polite' });
  const log = h('ul', { class: 'plain log' });
  const scanSlot = h('div', {});
  const checkBtn = h('button', { class: 'btn primary', type: 'submit' }, 'Prüfen');

  const check = async (code) => {
    if (!code.trim()) return;
    await act(checkBtn, async () => {
      try {
        showResult(await api(`/api/pickup/${encodeURIComponent(code.trim())}`));
      } catch (err) {
        result.replaceChildren(h('div', { class: 'card result bad' }, h('h2', {}, '✕ ', err.message)));
      }
    });
  };

  const showResult = (r) => {
    const confirmBtn = r.valid ? h('button', {
      class: 'btn primary big-btn', onClick: (e) => act(e.currentTarget, async () => {
        await api(`/api/pickup/${encodeURIComponent(r.code)}/confirm`, { method: 'POST' });
        toast(`✓ ${r.menu_name} ausgegeben`);
        log.prepend(h('li', {}, h('span', { class: 'muted' }, new Date(Date.now() + state.clockOffsetMs).toTimeString().slice(0, 5)), ` ${r.code} · ${r.menu_name} · ${r.guest_name}`));
        result.replaceChildren(); input.value = ''; input.focus();
      }),
    }, 'Ausgabe bestätigen') : null;
    result.replaceChildren(h('div', { class: `card result ${r.valid ? (r.warnings.length ? 'warn' : 'good') : 'bad'}` },
      h('div', { class: 'result-head' }, pill(r.type_label, r.type === 'preorder' ? 'brand' : 'rescue'), h('span', { class: 'code small' }, r.code)),
      h('h2', {}, r.valid ? '✓ ' : '✕ ', r.menu_name),
      h('p', {}, `${r.guest_name} · ${r.guest_email}`),
      r.valid ? h('p', { class: 'charge' }, 'Zu verrechnen: ', h('strong', {}, chf(r.price_cents))) : null,
      r.problems.map((p) => h('div', { class: 'notice error' }, p)),
      r.warnings.map((w) => h('div', { class: 'notice warn' }, w)),
      confirmBtn));
    confirmBtn?.focus(); // Enter bestätigt direkt
  };

  const startScanner = async () => {
    const video = h('video', { class: 'scanner', playsinline: true, muted: true });
    const stopBtn = h('button', { class: 'btn ghost small', onClick: () => stop() }, 'Kamera schliessen');
    scanSlot.replaceChildren(h('div', { class: 'card scan-card' }, video, stopBtn));
    let stream, running = true;
    const stop = () => { running = false; stream?.getTracks().forEach((t) => t.stop()); scanSlot.replaceChildren(); };
    state.cleanup.push(stop);
    try {
      stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
    } catch {
      stop(); toast('Kein Kamerazugriff – Code bitte eintippen oder Handscanner verwenden.', 'error'); return;
    }
    video.srcObject = stream; await video.play();
    const decode = await makeQrDecoder();
    const loop = async () => {
      if (!running) return;
      const code = await decode(video).catch(() => null);
      if (code) { stop(); input.value = code; check(code); return; }
      setTimeout(loop, 250);
    };
    loop();
  };

  setView(main,
    h('div', { class: 'page-head' }, h('div', {}, h('h1', {}, 'Ausgabe & Kasse'),
      h('p', { class: 'muted' }, 'QR-Code scannen (Kamera oder Handscanner) oder Code eintippen.'))),
    h('form', { class: 'card scan-form', onSubmit: (e) => { e.preventDefault(); check(input.value); } },
      h('label', { for: 'code' }, 'Abhol-Code'),
      h('div', { class: 'inline' }, input, checkBtn,
        navigator.mediaDevices?.getUserMedia && !state.staticDemo ? h('button', { class: 'btn ghost', type: 'button', onClick: startScanner }, '📷 Kamera') : null)),
    scanSlot, result,
    h('div', { class: 'card' }, h('h2', {}, 'In dieser Sitzung ausgegeben'), log));
  input.focus();
}

/** QR-Erkennung: native BarcodeDetector (Android/Chrome) oder Fallback jsQR (lädt erst bei Bedarf). */
async function makeQrDecoder() {
  if ('BarcodeDetector' in window) {
    const detector = new window.BarcodeDetector({ formats: ['qr_code'] });
    return async (video) => (await detector.detect(video))[0]?.rawValue;
  }
  if (!window.jsQR) {
    await new Promise((resolve, reject) => {
      const s = document.createElement('script');
      s.src = 'https://cdn.jsdelivr.net/npm/jsqr@1.4.0/dist/jsQR.js';
      s.onload = resolve; s.onerror = reject;
      document.head.append(s);
    });
  }
  const canvas = document.createElement('canvas');
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  return async (video) => {
    if (!video.videoWidth) return null;
    canvas.width = video.videoWidth; canvas.height = video.videoHeight;
    ctx.drawImage(video, 0, 0);
    return window.jsQR(ctx.getImageData(0, 0, canvas.width, canvas.height).data, canvas.width, canvas.height)?.data;
  };
}

// ------------------------------------------------------------------ Start

async function boot() {
  const [config, meta, me] = await Promise.all([api('/api/config'), api('/api/meta'), api('/api/auth/me')]);
  state.demo = config.demo_mode;
  state.staticDemo = !!config.static_demo;
  state.allergens = meta.allergens;
  state.user = me.user;
  await renderDemoBar();
  window.addEventListener('hashchange', render);
  render();
}

boot().catch((err) => setView(main,h('div', { class: 'notice error' }, `App konnte nicht starten: ${err.message}`)));
