"""Fachliche Modelle des Haushaltsbuchs."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

KATEGORIEN = frozenset(
    {"lebensmittel", "miete", "mobilitaet", "freizeit", "gehalt", "sonstiges"}
)


class UngueltigeBuchung(ValueError):
    """Wird geworfen, wenn eine Buchung ungültige Werte enthält."""


@dataclass(frozen=True)
class Buchung:
    """Eine einzelne Buchung. Positive Beträge sind Einnahmen, negative Ausgaben."""

    datum: date
    betrag: Decimal
    kategorie: str
    beschreibung: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.betrag, Decimal) or not self.betrag.is_finite():
            raise UngueltigeBuchung(f"Betrag muss ein endlicher Decimal sein: {self.betrag!r}")
        if self.betrag == 0:
            raise UngueltigeBuchung("Betrag darf nicht 0 sein")
        if self.betrag.as_tuple().exponent < -2:
            raise UngueltigeBuchung(f"Betrag hat mehr als 2 Nachkommastellen: {self.betrag}")
        if self.kategorie not in KATEGORIEN:
            raise UngueltigeBuchung(
                f"Unbekannte Kategorie {self.kategorie!r}, erlaubt: {', '.join(sorted(KATEGORIEN))}"
            )
