"""Command line interface: haushaltsbuch new | list."""

import argparse
import datetime
import sys
from decimal import Decimal, InvalidOperation

from haushaltsbuch.models import Transaction
from haushaltsbuch.storage import JsonStorage

EXIT_OK = 0
EXIT_INVALID_INPUT = 1


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="haushaltsbuch")
    parser.add_argument("--file", default="haushaltsbuch.json", help="path to the JSON file")
    commands = parser.add_subparsers(dest="command", required=True)

    new = commands.add_parser("new", help="add a transaction")
    new.add_argument("amount", help="e.g. -12.50 for an expense, 2000 for income")
    new.add_argument("category")
    new.add_argument("--description", default="")
    new.add_argument("--date", default=None, help="YYYY-MM-DD, default: today")

    commands.add_parser("list", help="show all transactions")
    return parser


def _parse_transaction(args: argparse.Namespace) -> Transaction:
    date = datetime.date.fromisoformat(args.date) if args.date else datetime.date.today()
    return Transaction(date, Decimal(args.amount), args.category, args.description)


def _add_transaction(storage: JsonStorage, args: argparse.Namespace) -> int:
    try:
        transaction = _parse_transaction(args)
    except (ValueError, InvalidOperation) as error:
        print(f"Error: {error}", file=sys.stderr)
        return EXIT_INVALID_INPUT
    storage.add(transaction)
    print("Transaction saved.")
    return EXIT_OK


def _list_transactions(storage: JsonStorage) -> int:
    for t in storage.all():
        print(f"{t.date.isoformat()}  {t.amount:>10}  {t.category:<12}  {t.description}")
    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    storage = JsonStorage(args.file)
    if args.command == "new":
        return _add_transaction(storage, args)
    return _list_transactions(storage)


if __name__ == "__main__":
    sys.exit(main())
