"""Baut die Offline-Demo von ResteRetter als einzelne HTML-Datei.

    py demo/build_demo.py

Ergebnis:
    demo/ResteRetter_Demo.html  – eine Datei zum Verschicken (Teams, Mail) und Doppelklicken
    demo/artifact.html          – dieselbe Seite als Fragment für die Veröffentlichung als Link

Die Demo verwendet die echte Oberfläche (app/static/) und ersetzt nur den Server durch
demo/mock-api.js (Daten im Browser). Nach Änderungen an der App einfach neu bauen.
"""
import base64
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "app" / "static"
DEMO = ROOT / "demo"
QR_LIB = "https://cdnjs.cloudflare.com/ajax/libs/qrcode-generator/1.4.4/qrcode.min.js"


def data_uri(path: Path, mime: str) -> str:
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"


def main():
    logo = data_uri(STATIC / "logo.png", "image/png")
    favicon = data_uri(STATIC / "favicon.png", "image/png")
    css = (STATIC / "styles.css").read_text(encoding="utf-8")
    app_js = (STATIC / "app.js").read_text(encoding="utf-8").replace("/static/logo.png", logo)
    mock_js = (DEMO / "mock-api.js").read_text(encoding="utf-8")
    index = (STATIC / "index.html").read_text(encoding="utf-8")

    body = re.search(r"<body>(.*?)<script", index, re.S).group(1).strip().replace("/static/logo.png", logo)
    for name, code in (("app.js", app_js), ("mock-api.js", mock_js)):
        assert "</script" not in code.lower(), f"{name} enthält </script> – würde die Seite zerbrechen"

    scripts = (f'<script src="{QR_LIB}"></script>\n'
               f"<script>\n{mock_js}\n</script>\n"
               f'<script type="module">\n{app_js}\n</script>')

    full = f"""<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#1e2b24">
<title>ResteRetter Demo</title>
<link rel="icon" type="image/png" href="{favicon}">
<style>
{css}
</style>
</head>
<body>
{body}
{scripts}
</body>
</html>
"""
    # Fragment für die Veröffentlichung: Doctype/Head setzt die Plattform selbst
    fragment = f"""<title>ResteRetter Demo</title>
<style>
{css}
</style>
{body}
{scripts}
"""
    (DEMO / "ResteRetter_Demo.html").write_text(full, encoding="utf-8")
    (DEMO / "artifact.html").write_text(fragment, encoding="utf-8")
    print(f"ResteRetter_Demo.html: {len(full) // 1024} KB")
    print(f"artifact.html: {len(fragment) // 1024} KB")


if __name__ == "__main__":
    main()
