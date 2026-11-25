# User Stories des MVP – Akzeptanzkriterien und Nachvollziehbarkeit

Ergänzt die M2-Abgabe um die **Akzeptanzkriterien (AK)**, die im M2-Feedback gefehlt haben.
Jedes AK hat einen automatisierten Test (`test_…_akN_…`). Damit ist die Kette
**User Story → Code → Test** vollständig nachvollziehbar.

MVP = alle **Must**-Stories (11 Stories, 39 SP). Should/Could/Won't sind nicht umgesetzt.

| ID | Story (Kurzform) | Prio | SP | Code (Backend) | Frontend-View | Tests |
|---|---|---|---|---|---|---|
| US-01 | Wochen-Menüplan mit Preisen & Allergenen | Must | 3 | `app/menus.py` → `week_plan` | `viewMenuplan` | `tests/test_us01_menuplan.py` |
| US-02 | Menü bis 10:00 vorbestellen | Must | 5 | `app/preorders.py` → `create_preorder`, `app/rules.py` → `ordering_open` | `viewMenuplan` | `tests/test_us02_us03_preorders.py` |
| US-03 | Vorbestellung ändern/stornieren | Must | 3 | `app/preorders.py` → `change_preorder`, `cancel_preorder` | `viewMenuplan` | `tests/test_us02_us03_preorders.py` |
| US-04 | Abhol-Code (QR) | Must | 3 | `app/codes.py` → `qr_code`, `app/rules.py` → `new_pickup_code` | `viewCodes` | `tests/test_us04_codes.py` |
| US-05 | Login mit Firmen-E-Mail ohne Passwort | Must | 3 | `app/auth.py` | `viewLogin` | `tests/test_us05_login.py` |
| US-06 | Restportionen günstiger reservieren | Must | 5 | `app/rescue.py` → `reserve`, `cancel_reservation` | `viewRescue` | `tests/test_us06_us12_rescue.py` |
| US-10 | Menüs erfassen & aus Vorwoche kopieren | Must | 5 | `app/menus.py` → `create_menu`, `update_menu`, `copy_week` | `viewKitchenMenus` | `tests/test_us10_menus.py` |
| US-11 | Vorbestellungen pro Menü zum Bestellschluss | Must | 3 | `app/kitchen.py` → `summary` | `viewKitchenDashboard` | `tests/test_us11_summary.py` |
| US-12 | Restportionen freigeben | Must | 3 | `app/rescue.py` → `create_offer`, `update_offer` | `viewKitchenRescue` | `tests/test_us06_us12_rescue.py` |
| US-13 | Abhol-Codes scannen & abhaken | Must | 3 | `app/codes.py` → `check_code`, `confirm_pickup` | `viewCashier` | `tests/test_us13_pickup.py` |
| US-14 | Produziert/ausgegeben/entsorgt erfassen | Must | 3 | `app/kitchen.py` → `get_tally`, `save_tally` | `viewKitchenTally` | `tests/test_us14_tally.py` |

---

## Akzeptanzkriterien

### US-01 – Als Gast möchte ich den Wochen-Menüplan mit Preisen und Allergenen sehen, damit ich mein Mittagessen planen kann.
1. Der Plan zeigt Montag bis Freitag der gewählten Woche.
2. Jedes Menü zeigt Name, Beschreibung, Preis in CHF und die deklarierten Allergene (14 Allergene nach LIV).
3. Pro Tag ist sichtbar, ob Vorbestellen noch möglich ist (offen bis 10:00 / Bestellschluss vorbei / vergangen).
4. Man kann zur Vor- und Folgewoche blättern.
5. Man sieht nur Menüs der eigenen Kantine.

### US-02 – Als Gast möchte ich bis 10:00 ein Menü vorbestellen, damit mein Wunschmenü sicher für mich reserviert ist.
1. Vor dem Bestellschluss kann ein Menü vorbestellt werden. Die Bestätigung enthält einen Abhol-Code.
2. Ab 10:00 Uhr am Menütag (und an vergangenen Tagen) wird die Bestellung mit einer verständlichen Meldung abgelehnt.
3. Für kommende Tage kann jederzeit vorbestellt werden.
4. Pro Gast und Tag ist höchstens eine Vorbestellung möglich.
5. Menüs fremder Kantinen können nicht bestellt werden.

### US-03 – Als Gast möchte ich meine Vorbestellung bis zum Bestellschluss ändern oder stornieren, damit ich flexibel bleibe.
1. Vor dem Bestellschluss kann auf ein anderes Menü desselben Tages gewechselt werden. Der Abhol-Code bleibt gleich.
2. Ein Wechsel auf ein Menü eines anderen Tages ist nicht möglich.
3. Vor dem Bestellschluss kann storniert werden. Danach ist eine neue Bestellung möglich.
4. Nach dem Bestellschluss ist weder Ändern noch Stornieren möglich.
5. Fremde Vorbestellungen können nicht verändert werden.

### US-04 – Als Gast möchte ich einen Abhol-Code (QR) erhalten, damit ich mein Menü ohne Anstehen abholen kann.
1. Jede Vorbestellung und jede Rettung hat einen eindeutigen, gut lesbaren Code (z.B. `V-7K3PQA`, ohne verwechselbare Zeichen 0/O, 1/I/L).
2. Der Code wird als QR-Grafik angezeigt (Ansicht «Meine Codes»).
3. Die QR-Grafik sehen nur die Besitzerin/der Besitzer und das Personal der Kantine.

### US-05 – Als Gast möchte ich mich mit meiner Firmen-E-Mail ohne Passwort anmelden, damit der Einstieg schnell und sicher ist.
1. Wer eine E-Mail-Adresse mit der Domain einer angeschlossenen Kantine eingibt, erhält einen Login-Link und ist nach dem Klick als Gast angemeldet.
2. Andere Domains und ungültige Adressen werden abgelehnt.
3. Der Link ist einmalig verwendbar und 15 Minuten gültig.
4. Personal (Küche/Kasse) behält die vom Betreiber vergebene Rolle. Gross-/Kleinschreibung der E-Mail spielt keine Rolle.
5. Ohne Anmeldung gibt es keinen Zugriff. Gäste haben keinen Zugriff auf Küchen- und Kassenfunktionen.

### US-06 – Als Gast möchte ich übrig gebliebene Portionen günstiger reservieren, damit ich spare und Food Waste vermeide.
1. Gäste sehen die heutigen Angebote mit Originalpreis, reduziertem Preis, verfügbaren Portionen und Abholzeit. Nach der Reservation erhalten sie einen Abhol-Code (`R-…`).
2. Es kann nicht überbucht werden. Ist alles reserviert, erscheint «vergriffen». Gleichzeitige Reservationen sind per DB-Transaktion abgesichert.
3. Pro Gast und Angebot ist eine Portion reservierbar.
4. Nach Ende der Abholzeit ist keine Reservation mehr möglich.
5. Eine Reservation kann storniert werden, die Portion wird dann wieder frei.

### US-10 – Als Küchenchef/in möchte ich Menüs erfassen und aus Vorwochen kopieren, damit ich den Wochenplan schnell publiziere.
1. Ein Menü (Tag, Name, Beschreibung, Preis, Allergene) kann erfasst werden und ist sofort für Gäste sichtbar.
2. Pflichtfelder und Plausibilität werden geprüft: Name, Preis zwischen 0 und 100 CHF, bekannte Allergene, kein vergangener Tag, nur Mo–Fr.
3. Menüs können bearbeitet werden.
4. Alle Menüs der Vorwoche lassen sich mit einem Klick in die angezeigte Woche übernehmen. Vergangene Tage und bereits vorhandene Menüs werden übersprungen (keine Duplikate).
5. Menüs mit Bestellungen können nicht gelöscht werden.

### US-11 – Als Küchenchef/in möchte ich zum Bestellschluss die Vorbestellungen pro Menü sehen, damit ich die Produktionsmenge festlege.
1. Pro Menü wird die Anzahl Vorbestellungen angezeigt, zusätzlich das Total.
2. Stornierte Bestellungen zählen nicht.
3. Nach dem Bestellschluss sind die Zahlen als «final» gekennzeichnet. Vorher aktualisiert sich die Ansicht automatisch.
4. Auch andere Tage können angezeigt werden.

### US-12 – Als Küchenpersonal möchte ich Restportionen mit Anzahl, Rabatt und Abholzeit freigeben, damit sie gerettet werden.
1. Für ein heutiges Menü können Anzahl, Rabatt (%) und Abholfenster erfasst werden. Der Preis wird kaufmännisch auf 10 Rappen gerundet.
2. Freigeben ist nur für Menüs des heutigen Tages möglich.
3. Ungültige Eingaben werden abgelehnt: 0 Portionen, Rabatt über 90 %, Ende vor Beginn, Abholzeit bereits vorbei.
4. Pro Menü gibt es ein Angebot. Korrekturen erfolgen über die Anzahl.
5. Die Anzahl kann angepasst werden, aber nicht unter die bereits reservierten Portionen.

### US-13 – Als Kassenpersonal möchte ich Abhol-Codes scannen und abhaken, damit die Ausgabe korrekt abgerechnet wird.
1. Nach Scan oder Eingabe des Codes werden Art, Menü, Gast und der zu verrechnende Preis angezeigt.
2. Die Ausgabe kann bestätigt werden. Ein zweites Abholen wird mit Uhrzeit der ersten Abholung abgelehnt.
3. Stornierte Bestellungen und Codes eines anderen Tages werden abgelehnt.
4. Unbekannte Codes führen zu einer klaren Meldung.
5. Die Eingabe ist tolerant: Kleinbuchstaben und fehlender Bindestrich werden akzeptiert.
6. Bei geretteten Portionen ausserhalb der Abholzeit erscheint ein Hinweis, der die Ausgabe aber nicht blockiert.
7. Codes anderer Kantinen sind unbekannt.

### US-14 – Als Küchenchef/in möchte ich täglich produzierte, ausgegebene und entsorgte Portionen erfassen, damit eine Datenbasis entsteht.
1. Pro Menü und Tag können Produziert, Ausgegeben und Entsorgt gespeichert und wieder angezeigt werden.
2. Werte können korrigiert werden (überschreiben).
3. Plausibilität: nur ganze Zahlen ≥ 0, und Ausgegeben + Entsorgt ≤ Produziert.
4. Für zukünftige Tage ist keine Erfassung möglich.
5. Die über die App ausgegebenen Portionen werden als Vorschlag angezeigt.
