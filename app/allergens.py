"""Die 14 deklarationspflichtigen Allergene gemäss Schweizer Lebensmittelrecht (LIV, Anhang 6)."""

ALLERGENS = {
    "gluten": "Gluten",
    "krebstiere": "Krebstiere",
    "eier": "Eier",
    "fisch": "Fisch",
    "erdnuesse": "Erdnüsse",
    "soja": "Soja",
    "milch": "Milch/Laktose",
    "schalenfruechte": "Schalenfrüchte",
    "sellerie": "Sellerie",
    "senf": "Senf",
    "sesam": "Sesam",
    "sulfite": "Sulfite",
    "lupinen": "Lupinen",
    "weichtiere": "Weichtiere",
}


def to_list(stored: str) -> list[str]:
    return [a for a in (stored or "").split(",") if a]


def to_stored(codes) -> str:
    return ",".join(sorted(set(codes)))
