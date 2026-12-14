from datetime import date
from decimal import Decimal

from haushaltsbuch.modelle import Buchung
from haushaltsbuch.speicher import JsonSpeicher


def test_leerer_speicher_ohne_datei(tmp_path):
    assert JsonSpeicher(tmp_path / "fehlt.json").alle() == []


def test_hinzufuegen_und_wieder_laden(tmp_path):
    pfad = tmp_path / "buch.json"
    buchung = Buchung(date(2026, 12, 1), Decimal("-0.10"), "freizeit", "Kaugummi")
    JsonSpeicher(pfad).hinzufuegen(buchung)
    assert JsonSpeicher(pfad).alle() == [buchung]
