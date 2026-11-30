# ResteRetter über einen Cloudflare-Tunnel teilen

Die App läuft auf deinem Laptop. Ein Cloudflare-Tunnel macht sie über eine öffentliche
**https-Adresse** erreichbar, z.B. `https://irgendwas-zufaellig.trycloudflare.com`.
Alle, die den Link haben, sehen **dieselbe App mit denselben Daten**, auf PC und Handy.

Ideal für **Usability-Tests (M4)** und Live-Demos: Dank HTTPS funktioniert auch der **Kamera-Scan** an der Kasse.

## Einmalig: cloudflared installieren

```powershell
winget install --id Cloudflare.cloudflared -e
```

Für diese schnelle Variante braucht es **kein Cloudflare-Konto**.

## Starten (jedes Mal)

Zwei PowerShell-Fenster, beide im Projektordner `resteretter`:

**Fenster 1 – die App** (mit `--proxy`, damit Login-Links die öffentliche Adresse verwenden):
```powershell
.venv\Scripts\python.exe run.py --proxy
```

**Fenster 2 – der Tunnel:**
```powershell
& "C:\Program Files (x86)\cloudflared\cloudflared.exe" tunnel --url http://localhost:5000
```

Nach ein paar Sekunden erscheint im Kasten:

```
Your quick Tunnel has been created! Visit it at:
https://….trycloudflare.com
```

Diese Adresse ans Team oder an die Testpersonen schicken. Beide Fenster offen lassen.

## Beenden

In beiden Fenstern **Ctrl + C**. Danach ist der Link tot.

## Gut zu wissen

- **Neue Adresse bei jedem Start.** Die Gratis-Variante («Quick Tunnel») vergibt jedes Mal eine zufällige
  Adresse. Eine feste Adresse gibt es mit einem Cloudflare-Konto und einem «Named Tunnel» (eigene Domain nötig).
- **Nur solange der Laptop läuft.** Laptop zu, Ruhezustand oder WLAN weg bedeutet: App nicht erreichbar.
- **Öffentlich im Demo-Modus.** Wer den Link kennt, kann sich mit jeder `@muster-ag.ch`-Adresse anmelden und
  über die Demo-Leiste die Daten zurücksetzen. Mit den fiktiven Demo-Daten ist das unproblematisch.
  **Keine echten Personendaten erfassen.** Den Link nur gezielt weitergeben und den Tunnel nach dem Test beenden.
- **Keine Garantie.** Cloudflare gibt für Quick Tunnels keine Verfügbarkeitsgarantie – für Tests und Demos reicht das,
  für den Betrieb nicht (siehe `online-stellen.md`).
- **Menüplan bleibt aktuell.** Im Demo-Modus übernimmt eine leere aktuelle Woche automatisch die Menüs der letzten Woche.
