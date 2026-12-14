"""Ablage von Buchungen in einer JSON-Datei."""

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

from haushaltsbuch.modelle import Buchung


class JsonSpeicher:
    """Speichert Buchungen als Liste von Objekten in einer JSON-Datei."""

    def __init__(self, pfad: Path | str) -> None:
        self.pfad = Path(pfad)

    def alle(self) -> list[Buchung]:
        if not self.pfad.exists():
            return []
        daten = json.loads(self.pfad.read_text(encoding="utf-8"))
        return [
            Buchung(
                datum=date.fromisoformat(eintrag["datum"]),
                betrag=Decimal(eintrag["betrag"]),
                kategorie=eintrag["kategorie"],
                beschreibung=eintrag.get("beschreibung", ""),
            )
            for eintrag in daten
        ]

    def hinzufuegen(self, buchung: Buchung) -> None:
        buchungen = self.alle() + [buchung]
        daten = [
            {
                "datum": b.datum.isoformat(),
                "betrag": str(b.betrag),  # als String, damit kein Float-Rundungsfehler entsteht
                "kategorie": b.kategorie,
                "beschreibung": b.beschreibung,
            }
            for b in buchungen
        ]
        self.pfad.write_text(json.dumps(daten, ensure_ascii=False, indent=2), encoding="utf-8")
