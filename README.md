# ResteRetter – MVP

*Vorbestellen statt wegwerfen – die App gegen Food Waste in Kantinen.*
Projektarbeit Digitale Produkte (dpte), FHNW, HS 2026 – Gruppe 7.

Das MVP setzt alle **11 Must-Stories (39 SP)** aus M2 als durchgängigen Prozess um:

```
Küche erfasst Menüplan → Gast bestellt bis 10:00 vor → Küche sieht Mengen beim Bestellschluss
→ Ausgabe per QR-Code → Küche gibt Reste frei → Gast rettet Portion günstiger → Kasse hakt ab
→ Küche erfasst produziert / ausgegeben / entsorgt
```

| Rolle | Funktionen |
|---|---|
| **Gast** (Mitarbeitende) | Menüplan, Vorbestellen/Ändern/Stornieren, Abhol-QR-Code, Essen retten |
| **Küche** | Übersicht Vorbestellungen, Menüplan verwalten (inkl. Vorwoche kopieren), Reste freigeben, Tageserfassung, Kasse |
| **Kasse** | Codes scannen/eintippen, Ausgabe bestätigen |

## Starten

Voraussetzung: Python 3.11 oder neuer.

```powershell
git clone https://github.com/simonlucafricker-ai/resteretter.git   # oder ZIP entpacken
cd resteretter
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
py run.py
```

Danach <http://localhost:5000> öffnen. Beim ersten Start werden Demo-Daten angelegt.

- `py run.py --reset` – Datenbank löschen und frische Demo-Daten anlegen
- `py run.py --host 0.0.0.0` – im WLAN erreichbar, z.B. für Tests auf dem Handy (`http://<IP-des-Laptops>:5000`)
- `py -m pytest` – alle automatisierten Tests ausführen

> **Windows-Hinweis:** Liegt der Projektordner sehr tief (Pfad länger als ca. 150 Zeichen), kann
> `pip install` am Windows-Pfadlimit scheitern. Dann den Ordner z.B. nach `C:\dev\resteretter` verschieben.

### Ausprobieren ohne Installation (Offline-Demo)

[`demo/ResteRetter_Demo.html`](demo/ResteRetter_Demo.html) ist eine einzelne Datei: herunterladen bzw. verschicken,
doppelklicken, fertig. Sie verwendet die echte Oberfläche, ersetzt aber den Server durch
[`demo/mock-api.js`](demo/mock-api.js), das dieselben Regeln im Browser nachbildet.
Einschränkungen: Daten bleiben nur in diesem Browser (kein Austausch zwischen Geräten), kein Kamera-Scan.
Nach Änderungen an der App neu bauen mit `.venv\Scripts\python.exe demo\build_demo.py`.

### Vom Laptop aus teilen (Cloudflare-Tunnel)

Die echte App per `https://…trycloudflare.com`-Link fürs Team oder für Testpersonen freigeben, solange der
Laptop läuft. Gemeinsame Daten, Kamera-Scan funktioniert. Anleitung: [`docs/cloudflare-tunnel.md`](docs/cloudflare-tunnel.md).

### Online stellen

Die App läuft auch auf einem Webserver. Team und Dozentin öffnen dann nur einen Link.
Schritt-für-Schritt-Anleitung für den Gratis-Hoster PythonAnywhere: [`docs/online-stellen.md`](docs/online-stellen.md).
Der Server startet die App über [`wsgi.py`](wsgi.py).

### Demo-Konten

Es gibt keine Passwörter. Login per Magic Link. Im Demo-Modus erscheint der Link direkt im Browser.

| E-Mail | Rolle |
|---|---|
| `anna.muster@muster-ag.ch` (oder jede andere `@muster-ag.ch`) | Gast |
| `kueche@muster-ag.ch` | Küche |
| `kasse@muster-ag.ch` | Kasse |

## Demo-Ablauf für das Sprint-Review (ca. 8 Minuten)

Über die dunkle **Demo-Leiste** oben lässt sich die Uhrzeit verstellen. So kann man den ganzen Tag zeigen, ohne zu warten.

1. **09:55** – Als *Anna* anmelden, im Menüplan das heutige Menü vorbestellen. Unter «Meine Codes» erscheint der QR-Code.
2. Ein anderes Menü «stattdessen wählen» und wieder zurück (US-03).
3. **10:05** – Stornieren geht nicht mehr («Bestellschluss vorbei»). Abmelden, als *Küche* anmelden: Die Übersicht zeigt die finalen Zahlen pro Menü (US-11).
4. **13:35** – Unter «Reste freigeben» z.B. 5 Portionen mit 50 % freigeben (US-12).
5. Als *Anna* unter «Essen retten» eine Portion reservieren (US-06).
6. Als *Kasse* beide Codes eintippen (oder mit der Handykamera scannen) und die Ausgabe bestätigen. Ein zweites Scannen wird abgelehnt (US-13).
7. Als *Küche*: Tageserfassung ausfüllen (US-14), dann im Menüplan zur nächsten Woche wechseln und «Menüs der Vorwoche übernehmen» (US-10).
8. «Daten zurücksetzen» stellt den Ausgangszustand wieder her.

## Architektur

Passt zur TOGAF-Zielarchitektur aus M2: Standalone-Web-App/PWA, keine Installation beim Kunden,
Code-Scan im Browser, später erweiterbar um SSO, Kassen-API und Menü-Import.

```
Browser (Gast-Handy, Küchen-Tablet, Kassen-PC)
  └─ app/static/  index.html · app.js (Single-Page-App, kein Build) · styles.css
        │  JSON über HTTP (Session-Cookie)
Flask-Backend (app/)
  ├─ auth.py       US-05  Magic-Link-Login, Rollen
  ├─ menus.py      US-01, US-10
  ├─ preorders.py  US-02, US-03
  ├─ codes.py      US-04, US-13  Abhol-Codes, QR, Kasse
  ├─ rescue.py     US-06, US-12
  ├─ kitchen.py    US-11, US-14
  ├─ rules.py      reine Geschäftsregeln (Bestellschluss, Preisrundung, Codes)
  ├─ clock.py      zentrale Uhr (testbar, im Demo-Modus verstellbar)
  └─ demo.py       nur im Demo-Modus: Uhr verstellen, Daten zurücksetzen
SQLite (instance/resteretter.sqlite) – Schema: app/schema.sql
```

**Technologien:** Python 3 · Flask 3 · SQLite · segno (QR-Codes) · pytest · Vanilla JavaScript.
Bewusst ohne Frontend-Framework und Build-Schritt, damit alle im Team den Code lesen und ändern können.

**Wichtige Designentscheide**

- **Zentrale Uhr (`clock.py`)**: Alle Zeitregeln hängen an einer Uhr. Tests setzen eine feste Zeit, Demos verstellen sie.
- **Mandantenfähig**: Jede Abfrage ist auf die Kantine der angemeldeten Person beschränkt. Fremde Daten liefern «nicht gefunden».
- **Keine Überbuchung**: Reservationen laufen in einer `BEGIN IMMEDIATE`-Transaktion. Eindeutige Indizes verhindern Doppelbestellungen.
- **Datensparsam** (Datenschutz-Risiko aus M2): gespeichert werden nur E-Mail, Name und Rolle. Login-Tokens werden nur gehasht abgelegt.

## Dokumentation

| Dokument | Inhalt |
|---|---|
| [`praesentation/dpte_M3_ResteRetter.pptx`](praesentation/dpte_M3_ResteRetter.pptx) | M3-Präsentation (FHNW-Vorlage) |
| [`docs/sprintplan.md`](docs/sprintplan.md) | Rollen, Scrum-Rhythmus, 3 Sprints mit Zielen, Stories und Demos |
| [`docs/user-stories.md`](docs/user-stories.md) | Akzeptanzkriterien aller Must-Stories + Zuordnung Story → Code → Test |
| [`docs/definition-of-done.md`](docs/definition-of-done.md) | Definition of Done |
| [`docs/testbericht.md`](docs/testbericht.md) | Testergebnisse, manueller E2E-Test, gefundene und behobene Fehler |
| [`docs/testlauf.txt`](docs/testlauf.txt) | Ausgabe des letzten Testlaufs (71/71 bestanden) |

## Nicht im MVP (nach MoSCoW)

Push-Benachrichtigungen (US-07/08), Filter (US-09), Prognose (US-15), Monatsreport (US-16),
ESG-Export (US-17), persönlicher Impact (US-18), Multi-Standort-Admin (US-19), SSO (US-20),
Kassen-Anbindung (US-21), In-App-Zahlung (US-22), KI-Prognose (US-23).

## Schritte zum Produktivbetrieb

- Echter Mailversand für Login-Links (Mail-Dienst mit Standort CH) statt Ausgabe im Log
- Hosting in einer Cloud-Region Schweiz, PostgreSQL statt SQLite, HTTPS, `RR_DEMO_MODE=0`
- Admin-Oberfläche für Kantinen und Personalrollen (heute per Seed/DB)
- CSRF-Token zusätzlich zu SameSite-Cookies, Rate-Limit für Login-Anfragen

### Umgebungsvariablen

| Variable | Standard | Bedeutung |
|---|---|---|
| `RR_SECRET_KEY` | wird beim ersten Start zufällig erzeugt (`instance/secret_key`) | Signatur der Session-Cookies |
| `RR_DATABASE` | `instance/resteretter.sqlite` | Pfad zur Datenbank |
| `RR_DEMO_MODE` | `1` | `0` schaltet Demo-Leiste, Demo-Login-Link und Daten-Reset ab |
| `RR_TIMEZONE` | `Europe/Zurich` | Zeitzone für Bestellschluss und Abholzeiten, auch wenn der Server in UTC läuft |
| `RR_SECURE_COOKIES` | aus | `1` = Login-Cookie nur über HTTPS senden (online empfohlen) |

## Quellen und Hilfsmittel

- Der Code wurde mit KI-Unterstützung erstellt: **Claude (Anthropic)**, über Claude Code. Die Projektaufgabe erlaubt das ausdrücklich, Angabe gemäss Aufgabenstellung.
- Allergenliste: Verordnung des EDI betreffend die Information über Lebensmittel (LIV), Anhang 6.
- Bibliotheken: [Flask](https://flask.palletsprojects.com), [segno](https://segno.readthedocs.io), [pytest](https://pytest.org), [jsQR](https://github.com/cozmo/jsQR) (QR-Scan-Fallback, wird bei Bedarf von jsDelivr geladen).
