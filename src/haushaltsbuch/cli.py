"""Kommandozeile: haushaltsbuch neu | liste."""

import argparse
import sys
from datetime import date
from decimal import Decimal, InvalidOperation

from haushaltsbuch.modelle import Buchung, UngueltigeBuchung
from haushaltsbuch.speicher import JsonSpeicher


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="haushaltsbuch")
    parser.add_argument("--datei", default="haushaltsbuch.json", help="Pfad zur JSON-Datei")
    unter = parser.add_subparsers(dest="befehl", required=True)

    neu = unter.add_parser("neu", help="Buchung anlegen")
    neu.add_argument("betrag", help="z. B. -12.50 für eine Ausgabe, 2000 für eine Einnahme")
    neu.add_argument("kategorie")
    neu.add_argument("--beschreibung", default="")
    neu.add_argument("--datum", default=None, help="JJJJ-MM-TT, Standard: heute")

    unter.add_parser("liste", help="Alle Buchungen anzeigen")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    speicher = JsonSpeicher(args.datei)

    if args.befehl == "neu":
        try:
            datum = date.fromisoformat(args.datum) if args.datum else date.today()
            betrag = Decimal(args.betrag)
            buchung = Buchung(datum, betrag, args.kategorie, args.beschreibung)
        except (ValueError, InvalidOperation) as fehler:  # UngueltigeBuchung ist ein ValueError
            print(f"Fehler: {fehler}", file=sys.stderr)
            return 1
        speicher.hinzufuegen(buchung)
        print("Buchung gespeichert.")
        return 0

    for b in speicher.alle():
        print(f"{b.datum.isoformat()}  {b.betrag:>10}  {b.kategorie:<12}  {b.beschreibung}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
