from datetime import date
from decimal import Decimal

import pytest

from haushaltsbuch.modelle import Buchung, UngueltigeBuchung


def test_gueltige_buchung_ist_unveraenderlich():
    buchung = Buchung(date(2026, 12, 1), Decimal("-12.50"), "lebensmittel", "Wocheneinkauf")
    with pytest.raises(AttributeError):
        buchung.betrag = Decimal("1")  # type: ignore[misc]


@pytest.mark.parametrize(
    "betrag, kategorie",
    [
        (Decimal("0"), "lebensmittel"),
        (Decimal("1.234"), "lebensmittel"),
        (12.5, "lebensmittel"),
        (Decimal("10"), "gibtsnicht"),
    ],
)
def test_ungueltige_werte_werfen_ungueltige_buchung(betrag, kategorie):
    with pytest.raises(UngueltigeBuchung):
        Buchung(date(2026, 12, 1), betrag, kategorie)
