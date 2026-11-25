# Testbericht MVP – ResteRetter

**Stand:** 26.11.2026 · **Umgebung:** Windows 11, Python 3.13, Flask 3, Chromium · **Ergebnis:** 77 von 77 automatisierten Tests bestanden (71 Story-/Regel-Tests + 6 Tests für den Server-Betrieb in `test_server_setup.py`)

## 1. Automatisierte Tests (pytest)

Die Tests laufen mit einer festen Uhr (Di 24.11.2026, 09:00). Dadurch sind Regeln rund um den
Bestellschluss und die Abholzeit reproduzierbar testbar. Vollständige Liste: [`testlauf.txt`](testlauf.txt).

| Testdatei | Story | Tests | Ergebnis |
|---|---|---|---|
| `test_rules.py` | Geschäftsregeln (Unit) | 5 | ✅ |
| `test_us01_menuplan.py` | US-01 | 6 | ✅ |
| `test_us02_us03_preorders.py` | US-02, US-03 | 12 | ✅ |
| `test_us04_codes.py` | US-04 | 3 | ✅ |
| `test_us05_login.py` | US-05 | 9 | ✅ |
| `test_us06_us12_rescue.py` | US-06, US-12 | 12 | ✅ |
| `test_us10_menus.py` | US-10 | 7 | ✅ |
| `test_us11_summary.py` | US-11 | 4 | ✅ |
| `test_us13_pickup.py` | US-13 | 8 | ✅ |
| `test_us14_tally.py` | US-14 | 5 | ✅ |
| `test_server_setup.py` | Betrieb: Zeitzone, Demo-Uhr, Schlüssel, wsgi.py | 6 | ✅ |
| **Total** | | **77** | **77 bestanden** |

Ausführen: `py -m pytest` (im Ordner `resteretter`).

## 2. Manueller End-to-End-Test im Browser

Durchgespielt im Demo-Modus mit simulierter Uhrzeit:

| Schritt | Rolle | Erwartet | Ergebnis |
|---|---|---|---|
| Login mit `anna.muster@muster-ag.ch` per Magic Link | Gast | angemeldet, Menüplan sichtbar | ✅ |
| 09:55 – Menü Fleisch vorbestellen | Gast | Bestätigung mit Code `V-…` | ✅ |
| «Meine Codes» öffnen | Gast | QR-Code + Klartext-Code | ✅ |
| 10:05 – Küchen-Übersicht | Küche | «Zahlen sind final», 8 Vorbestellungen pro Menü aufgeteilt | ✅ |
| 13:35 – 5 Portionen Menü Fleisch mit 50 % freigeben | Küche | Preis CHF 8.00 statt 15.90 | ✅ |
| Portion retten | Gast | Code `R-…` + QR, «Noch 4 von 5» | ✅ |
| Code klein und ohne Bindestrich eingeben (`vjktajx`) | Kasse | wird erkannt, Preis CHF 15.90 | ✅ |
| Ausgabe mit Enter bestätigen, denselben Code erneut prüfen | Kasse | «Bereits abgeholt um 13:35 Uhr» | ✅ |
| Menüs der Vorwoche in KW 49 übernehmen | Küche | 15 Menüs übernommen | ✅ |
| Tageserfassung auf Handy-Breite (375 px) | Küche | kein horizontales Scrollen der Seite | ✅ (nach Fix B-03) |
| Browser-Konsole | alle | keine Fehler | ✅ |

## 3. Gefundene und behobene Fehler

| ID | Fehler | Gefunden durch | Ursache | Behebung | Status |
|---|---|---|---|---|---|
| B-01 | Rettungspreis falsch gerundet: 50 % von CHF 14.50 ergab CHF 7.20 statt 7.30 | Unit-Test `test_rettungspreis_…` und 3 Story-Tests | Pythons `round()` rundet x.5 zur geraden Zahl («Banker's Rounding») | Kaufmännische Rundung mit Ganzzahl-Arithmetik in `app/rules.py` | ✅ behoben, Test grün |
| B-02 | Auf der Küchen-Übersicht und auf «Reste freigeben» erschien der Text «null» | Manueller Browser-Test | Optionale Abschnitte (`null`) wurden direkt an `replaceChildren()` übergeben | Hilfsfunktion `setView()` filtert leere Abschnitte | ✅ behoben |
| B-03 | Küchentabellen ragten auf dem Handy über den Bildschirmrand, Name in der Kopfzeile brach um | Manueller Test mit 375 px Breite | Tabellen ohne Scroll-Container | Tabellen scrollen auf kleinen Bildschirmen horizontal, Name ausgeblendet | ✅ behoben |
| B-04 | An der Kasse wurde «Zu verrechnen» auch bei ungültigen Codes angezeigt | Manueller Test | fehlende Bedingung | Preis nur bei gültigem Code | ✅ behoben |
| B-05 | «Stornieren» (Vorbestellung und Reservation), «Menü löschen» und «Daten zurücksetzen» taten in manchen Browsern nichts | Rückmeldung aus dem Team-Test (26.11.) – Server-Log zeigte keine Anfrage, Browser-Konsole: «confirm() suppressed» | Die Sicherheitsabfrage nutzte `window.confirm()`. Browser, die Dialoge blockieren (z.B. eingebettete Browser), liefern still «Nein» | Eigener Bestätigungsdialog `confirmDialog()` in der App, unabhängig von Browser-Einstellungen | ✅ behoben, im Browser nachgetestet |

**Learning aus B-05:** Die automatisierten Tests prüfen die Server-Logik (Stornieren war dort korrekt),
nicht das Verhalten im Browser. Fehler in der Oberfläche fallen nur im manuellen Test auf – ein Argument
für Usability-Tests mit echten Nutzerinnen und Nutzern in M4.

## 4. Nicht getestet / bekannte Einschränkungen

- **QR-Scan per Kamera**: Die Kamera-Erkennung (BarcodeDetector bzw. Fallback jsQR) wurde ohne Kamera nicht automatisiert getestet. Die manuelle Code-Eingabe und USB-Handscanner (diese tippen wie eine Tastatur) funktionieren. → Im Validierungstest (M4) mit echtem Handy prüfen.
- **E-Mail-Versand**: Im MVP wird der Login-Link nur im Server-Log bzw. im Demo-Modus angezeigt, es gibt keinen echten Mailversand.
- **Last/Parallelität**: Die Überbuchung bei Rettungen ist per DB-Transaktion abgesichert, ein echter Lasttest wurde nicht gemacht.
