"""Command line interface: haushaltsbuch new | list | report | import."""

import argparse
import csv
import datetime
import re
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

from haushaltsbuch.models import Transaction
from haushaltsbuch.reports import monthly_expense_report
from haushaltsbuch.storage import JsonStorage, parse_csv_transactions

EXIT_OK = 0
EXIT_INVALID_INPUT = 1

CATEGORY_COLUMN_WIDTH = 10
AMOUNT_COLUMN_WIDTH = 12
PERCENTAGE_COLUMN_WIDTH = 9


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

    report = commands.add_parser("report", help="show the expenses of a month per category")
    report.add_argument("month", help="YYYY-MM")

    import_csv = commands.add_parser("import", help="import transactions from a CSV file")
    import_csv.add_argument("csv_file", help="path to the CSV file")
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


def format_amount(amount: Decimal) -> str:
    english = f"{amount:,.2f}"
    return english.translate(str.maketrans(",.", ".,")) + " €"


def format_percentage(percentage: Decimal) -> str:
    return f"{percentage:.1f}".replace(".", ",") + " %"


def _parse_month(text: str) -> tuple[int, int]:
    error = ValueError(f"Invalid month '{text}', expected YYYY-MM")
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}", text):
        raise error
    year, month = int(text[:4]), int(text[5:])
    try:
        datetime.date(year, month, 1)
    except ValueError:
        raise error from None
    return year, month


def _format_report_line(label: str, total: Decimal, percentage: Decimal) -> str:
    return (
        f"{label:<{CATEGORY_COLUMN_WIDTH}}"
        f"{format_amount(total):>{AMOUNT_COLUMN_WIDTH}}"
        f"{format_percentage(percentage):>{PERCENTAGE_COLUMN_WIDTH}}"
    )


def _show_monthly_report(storage: JsonStorage, args: argparse.Namespace) -> int:
    try:
        year, month = _parse_month(args.month)
    except ValueError as error:
        print(f"Error: {error}", file=sys.stderr)
        return EXIT_INVALID_INPUT
    report = monthly_expense_report(storage.all(), year, month)
    if not report.rows:
        print(f"No expenses in {args.month}.")
        return EXIT_OK
    print(f"Report {args.month}")
    for row in report.rows:
        print(_format_report_line(row.category, row.total, row.percentage))
    print(_format_report_line("Total", report.total, Decimal("100")))
    return EXIT_OK


def format_import_summary(imported: int, skipped: int) -> str:
    transactions = "transaction" if imported == 1 else "transactions"
    lines = "line" if skipped == 1 else "lines"
    return f"Imported {imported} {transactions}, skipped {skipped} {lines}."


def _import_transactions(storage: JsonStorage, args: argparse.Namespace) -> int:
    cannot_read = f"Error: Cannot read file '{args.csv_file}'"
    try:
        text = Path(args.csv_file).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        print(cannot_read, file=sys.stderr)
        return EXIT_INVALID_INPUT
    try:
        result = parse_csv_transactions(text)
    except csv.Error:
        print(cannot_read, file=sys.stderr)
        return EXIT_INVALID_INPUT
    except ValueError as error:
        print(f"Error: {error}", file=sys.stderr)
        return EXIT_INVALID_INPUT
    for line_error in result.errors:
        print(f"Error: line {line_error.line_number}: {line_error.reason}", file=sys.stderr)
    storage.add_all(result.transactions)
    print(format_import_summary(len(result.transactions), len(result.errors)))
    return EXIT_INVALID_INPUT if result.errors else EXIT_OK


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    storage = JsonStorage(args.file)
    if args.command == "new":
        return _add_transaction(storage, args)
    if args.command == "import":
        return _import_transactions(storage, args)
    if args.command == "report":
        return _show_monthly_report(storage, args)
    return _list_transactions(storage)


if __name__ == "__main__":
    sys.exit(main())
