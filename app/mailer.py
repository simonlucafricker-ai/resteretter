"""E-Mail-Versand.

Im MVP gibt es bewusst keinen SMTP-Server: Der Login-Link wird im Server-Log ausgegeben
(und im Demo-Modus zusätzlich im Browser angezeigt). Für den Betrieb wird hier ein
Mail-Dienst mit Standort CH angebunden (siehe README, Abschnitt "Nächste Schritte").
"""
from flask import current_app


def send_login_link(email: str, link: str) -> None:
    current_app.logger.info("Login-Link für %s: %s", email, link)
    print(f"[ResteRetter] Login-Link für {email}: {link}", flush=True)
