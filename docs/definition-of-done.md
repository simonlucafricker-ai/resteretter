# Definition of Done (DoD) – ResteRetter

Eine User Story gilt als **Done**, wenn alle Punkte erfüllt sind:

| # | Kriterium | Wie geprüft |
|---|---|---|
| 1 | Alle Akzeptanzkriterien der Story sind umgesetzt | Review durch Product Owner im Sprint-Review |
| 2 | Pro Akzeptanzkriterium existiert mindestens ein automatisierter Test | `tests/test_usXX_*.py`, Testname enthält `akN` |
| 3 | Die gesamte Testsuite ist grün | `py -m pytest` ohne Fehler |
| 4 | Die Story wurde einmal manuell im Browser durchgespielt (Desktop + Handy-Breite) | Demo-Modus, siehe README «Demo-Ablauf» |
| 5 | Fehlermeldungen sind auf Deutsch und verständlich für Endnutzer | manueller Test |
| 6 | Berechtigungen geprüft: Wer darf die Funktion nutzen, wer nicht? | Rollen-Tests (z.B. `test_gast_darf_nicht_abhaken`) |
| 7 | Code ist strukturiert: ein Modul pro Fachbereich, Story-ID im Docstring | Code-Review durch zweites Teammitglied |
| 8 | Zuordnung Story → Code → Test ist in `docs/user-stories.md` nachgeführt | Review |
| 9 | Gefundene Fehler sind behoben oder als Backlog-Item erfasst | `docs/testbericht.md` |
| 10 | Die Story ist im Sprint-Review demonstriert und vom PO abgenommen | Scrum-Board: Spalte «Done» |
