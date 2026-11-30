# ResteRetter online stellen (PythonAnywhere, gratis)

Danach ist die App unter **`https://<benutzername>.pythonanywhere.com`** erreichbar. Team und Dozentin
brauchen nur den Link, keine Installation. Die Demo-Konten funktionieren wie lokal.

Zeitaufwand: ca. 15 Minuten. Grundlage: die Hilfeseiten von PythonAnywhere zu Flask, Virtualenvs und
Datei-Upload. Beschriftungen in der Oberfläche können leicht abweichen.

## 1. Konto anlegen

Auf <https://www.pythonanywhere.com> ein Gratis-Konto (**Beginner**) anlegen. Der Benutzername wird Teil
der Adresse, z.B. `resteretter7` → `resteretter7.pythonanywhere.com`. Im Folgenden steht **`BENUTZER`**
für diesen Namen.

## 2. Code auf den Server holen

Oben auf **Consoles** → **Bash** öffnen. Dann **eine** der beiden Varianten:

**Variante A – von GitHub (empfohlen, Updates mit einem Befehl):**

```bash
git clone https://github.com/simonlucafricker-ai/resteretter.git
cd resteretter
```

Das Repository ist öffentlich, es braucht also keine Anmeldung. Wäre es privat, fragt Git nach Benutzername und Passwort. Als «Passwort» gibt man **nicht** das
GitHub-Passwort ein, sondern einen *Personal Access Token*: auf GitHub unter *Settings → Developer settings →
Personal access tokens → Fine-grained tokens* einen Token nur für das Repository `resteretter` mit Leserecht
(*Contents: Read-only*) erstellen. Den Token selbst eintippen und nirgends speichern oder weitergeben.

**Variante B – als ZIP:** Oben auf **Files** → orangen Upload-Knopf → `ResteRetter_MVP_Gruppe7.zip`
hochladen, dann in der Bash-Konsole:

```bash
unzip ResteRetter_MVP_Gruppe7.zip
cd resteretter
```

Der Code liegt jetzt in `/home/BENUTZER/resteretter`.

## 3. Python-Umgebung einrichten (in derselben Bash-Konsole)

```bash
mkvirtualenv resteretter --python=/usr/bin/python3.13
pip install -r requirements.txt
```

Falls Python 3.13 nicht angeboten wird: eine andere Version ab 3.11 nehmen (z.B. `python3.12`), dann
aber in Schritt 4 **dieselbe** Version wählen. Die Umgebung liegt danach in `/home/BENUTZER/.virtualenvs/resteretter`.

## 4. Web-App anlegen

1. Oben auf **Web** → **Add a new web app** → **Next**.
2. **Manual configuration** wählen (nicht «Flask» – das wäre für ein neues, leeres Projekt).
3. Dieselbe Python-Version wie in Schritt 3 wählen → **Next**.
4. Auf der Web-Seite ausfüllen:
   - **Source code:** `/home/BENUTZER/resteretter`
   - **Virtualenv:** `resteretter` eingeben und Enter drücken (wird zu `/home/BENUTZER/.virtualenvs/resteretter`)
5. Bei **WSGI configuration file** auf den Link klicken, den **ganzen Inhalt löschen** und ersetzen durch:

```python
import os
import sys

path = "/home/BENUTZER/resteretter"
if path not in sys.path:
    sys.path.insert(0, path)

os.environ["RR_DEMO_MODE"] = "1"        # Demo-Leiste und Demo-Login für Team und Dozentin
os.environ["RR_SECURE_COOKIES"] = "1"   # Login-Cookie nur über HTTPS

from wsgi import application  # noqa: E402
```

   `BENUTZER` durch den eigenen Benutzernamen ersetzen, dann **Save**.

6. Optional, aber empfohlen (falls auf der Web-Seite vorhanden):
   - **Static files:** URL `/static/` → Directory `/home/BENUTZER/resteretter/app/static`
   - **Force HTTPS:** einschalten
7. Oben auf den grünen **Reload**-Knopf klicken.

## 5. Testen

`https://BENUTZER.pythonanywhere.com` öffnen → Demo-Konto anklicken → «Anmelde-Link senden» → «Demo: Link öffnen».
Beim ersten Aufruf werden die Demo-Daten automatisch angelegt.

**Bonus für M4:** Weil die Seite über HTTPS läuft, funktioniert hier auch der **Kamera-Scan** an der Kasse
auf dem Handy. Lokal über `http://` erlauben die Browser keinen Kamerazugriff.

## Aktualisieren (neue Version)

**Mit GitHub (Variante A):** in der Bash-Konsole

```bash
cd ~/resteretter && git pull
workon resteretter && pip install -r requirements.txt
```

**Mit ZIP (Variante B):** neue ZIP über **Files** hochladen (alte überschreiben), dann

```bash
unzip -o ResteRetter_MVP_Gruppe7.zip
workon resteretter && pip install -r resteretter/requirements.txt
```

Danach auf **Web** → **Reload**. Die Daten bleiben erhalten, denn der Ordner `instance/` ist weder im
Repository noch in der ZIP.

## Wenn etwas nicht geht

- Auf der **Web**-Seite den **Error log** öffnen – dort steht die genaue Fehlermeldung.
- «ModuleNotFoundError: flask»: Virtualenv-Pfad in Schritt 4 prüfen, und ob `pip install` in der Umgebung lief (`workon resteretter`).
- «ModuleNotFoundError: wsgi»: Pfad in der WSGI-Datei prüfen (`/home/BENUTZER/resteretter`).
- Alles auf Anfang: In der Demo-Leiste **Daten zurücksetzen**.

## Gut zu wissen

- **Gratis-Konto:** Die Gratis-Web-App läuft zurzeit **einen Monat**. Auf der **Web**-Seite den gelben Knopf
  **«Run until 1 month from today»** klicken, um zu verlängern (PythonAnywhere schickt eine Woche vorher eine Mail).
  Vor der Präsentation kurz prüfen.
- **Nur 2 Konsolen:** Gratis-Konten dürfen höchstens 2 Bash-Konsolen gleichzeitig offen haben. Hängt eine Konsole
  (Eingaben kommen nicht an), unter **Consoles** eine andere öffnen oder die hängende schliessen.
- **Einfügen in die Konsole** funktioniert nicht in jedem Browser. Deshalb ist Variante A ohne Token (öffentliches
  Repository) am einfachsten.
- **Passwortschutz:** Unter **Web → Security → Password protection** lässt sich die ganze Seite mit Benutzername und
  Passwort schützen, z.B. bis zur Präsentation. Die Zugangsdaten dann gezielt ans Team und an die Dozentin geben.
- **Demo-Modus ist öffentlich:** Wer den Link kennt, kann sich mit jeder `@muster-ag.ch`-Adresse anmelden und die
  Daten zurücksetzen. Mit den fiktiven Demo-Daten ist das unproblematisch. **Keine echten Personendaten erfassen.**
- **Uhrzeit:** Die App rechnet immer in Schweizer Zeit, auch wenn der Server in UTC läuft. Der Bestellschluss 10:00 stimmt also.
- **Session-Schlüssel:** Beim ersten Start wird `instance/secret_key` automatisch erzeugt. Diese Datei nicht weitergeben.
