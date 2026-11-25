# Sprintplan M3 – Umsetzung MVP

**Zeitraum:** 26.10. – 4.12.2026 · 3 Sprints à 2 Wochen (time-boxed) · **Umfang:** 11 Must-Stories, 39 Story Points

## Rollen

| Rolle | Person | Verantwortung |
|---|---|---|
| Product Owner | Hana Kestic | Backlog pflegen und priorisieren (MoSCoW), Akzeptanzkriterien formulieren, Stories im Review abnehmen |
| Scrum Master | Luca Maag | Planning, Review und Retro moderieren, Timebox schützen, Hindernisse aus dem Weg räumen |
| Entwickler | Gerta Mahalla, Simon Fricker (unterstützt von Hana und Luca) | Umsetzung, Tests, Dokumentation, Demo |

## Scrum-Rhythmus pro Sprint

| Event | Wann | Inhalt |
|---|---|---|
| Sprint Planning | Montag, Sprintstart | Sprintziel festlegen, Stories aus dem priorisierten Backlog übernehmen |
| Kurz-Abstimmung | 2× pro Woche, 15 Min. | Was ist erledigt, was blockiert? Scrum-Board nachführen |
| Sprint Review | Freitag, Sprintende | Demo des lauffähigen Prototyps, PO prüft die [Definition of Done](definition-of-done.md) |
| Retrospektive | nach dem Review | Was behalten wir bei, was ändern wir? |

Scrum-Board: Backlog → In Arbeit → Test → Done

## Sprints

Velocity-Annahme: ca. 13 SP pro Sprint. Die Reihenfolge folgt der Priorität **und** der technischen Abhängigkeit:
Ohne Login und Menüplan kann niemand vorbestellen, ohne Vorbestellung gibt es nichts abzuholen.

### Sprint 1 · 26.10. – 6.11.2026 · 16 SP
**Sprintziel:** Durchstich – die Küche publiziert den Menüplan, der Gast bestellt vor.

| Story | Titel | SP |
|---|---|---|
| US-05 | Login mit Firmen-E-Mail ohne Passwort | 3 |
| US-10 | Menüs erfassen & aus Vorwoche kopieren | 5 |
| US-01 | Wochen-Menüplan mit Preisen & Allergenen | 3 |
| US-02 | Menü bis 10:00 vorbestellen | 5 |

**Demo 6.11.:** Der Küchenchef erfasst die Woche, ein Gast meldet sich an und bestellt bis 10:00 vor.

### Sprint 2 · 9.11. – 20.11.2026 · 12 SP
**Sprintziel:** Von der Bestellung bis zur Ausgabe.

| Story | Titel | SP |
|---|---|---|
| US-03 | Vorbestellung ändern / stornieren | 3 |
| US-04 | Abhol-Code (QR) | 3 |
| US-11 | Vorbestellungen pro Menü zum Bestellschluss | 3 |
| US-13 | Abhol-Codes scannen & abhaken | 3 |

**Demo 20.11.:** Der Gast ändert seine Bestellung, die Küche sieht um 10:00 die finalen Zahlen, die Kasse scannt den QR-Code.

### Sprint 3 · 23.11. – 4.12.2026 · 11 SP
**Sprintziel:** Reste retten & Datenbasis für das Food-Waste-Reporting.

| Story | Titel | SP |
|---|---|---|
| US-12 | Restportionen freigeben | 3 |
| US-06 | Restportionen günstiger reservieren | 5 |
| US-14 | Produziert / ausgegeben / entsorgt erfassen | 3 |
| – | Testbericht, Bugfixing, Dokumentation, Validierung (M4) vorbereiten | – |

**Demo 4.12.:** Die Küche gibt Reste frei, ein Gast rettet eine Portion, die Küche erfasst den Tag.

## Testen

Jede Story ist erst «Done», wenn pro Akzeptanzkriterium ein automatisierter Test existiert und die ganze Suite grün ist
(siehe [user-stories.md](user-stories.md) und [testbericht.md](testbericht.md)).
