"""Command line interface: haushaltsbuch new | list | report | import | edit | delete | serve."""

import argparse
import csv
import dataclasses
import datetime
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
from wsgiref.simple_server import make_server

from haushaltsbuch.formatting import (
    format_amount,
    format_percentage,
    is_year,
    parse_month,
    parse_year,
)
from haushaltsbuch.models import Transaction
from haushaltsbuch.reports import (
    Balance,
    filter_transactions,
    monthly_balance,
    monthly_expense_report,
    yearly_report,
)
from haushaltsbuch.storage import JsonStorage, UnknownTransactionId, parse_csv_transactions
from haushaltsbuch.web import create_app

EXIT_OK = 0
EXIT_INVALID_INPUT = 1

HOST = "127.0.0.1"
DEFAULT_PORT = 8000
MIN_PORT = 1
MAX_PORT = 65535

ID_COLUMN_WIDTH = 4
DATE_COLUMN_WIDTH = 10
COLUMN_GAP = "  "
CATEGORY_COLUMN_WIDTH = 10
AMOUNT_COLUMN_WIDTH = 12
PERCENTAGE_COLUMN_WIDTH = 9
PERIOD_COLUMN_WIDTH = 10
YEARLY_AMOUNT_COLUMN_WIDTH = 14


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="haushaltsbuch")
    parser.add_argument("--file", default="haushaltsbuch.json", help="path to the JSON file")
    commands = parser.add_subparsers(dest="command", required=True)

    new = commands.add_parser("new", help="add a transaction")
    new.add_argument("amount", help="e.g. -12.50 for an expense, 2000 for income")
    new.add_argument("category")
    new.add_argument("--description", default="")
    new.add_argument("--date", default=None, help="YYYY-MM-DD, default: today")

    list_parser = commands.add_parser(
        "list", help="show transactions, optionally filtered by month and category"
    )
    list_parser.add_argument("--month", default=None, help="YYYY-MM")
    list_parser.add_argument("--category", default=None)

    report = commands.add_parser("report", help="show a monthly or yearly report")
    report.add_argument("period", help="YYYY-MM or YYYY")

    import_csv = commands.add_parser("import", help="import transactions from a CSV file")
    import_csv.add_argument("csv_file", help="path to the CSV file")

    edit = commands.add_parser("edit", help="change fields of a transaction")
    edit.add_argument("transaction_id", type=int)
    edit.add_argument("--amount", default=None)
    edit.add_argument("--category", default=None)
    edit.add_argument("--description", default=None)
    edit.add_argument("--date", default=None, help="YYYY-MM-DD")

    delete = commands.add_parser("delete", help="delete a transaction")
    delete.add_argument("transaction_id", type=int)

    serve = commands.add_parser("serve", help="show the transactions in a browser")
    serve.add_argument("--port", type=int, default=DEFAULT_PORT)
    return parser


def _parse_amount(text: str) -> Decimal:
    return Decimal(text)


def _parse_date(text: str) -> datetime.date:
    return datetime.date.fromisoformat(text)


def _print_error(message: object) -> int:
    print(f"Error: {message}", file=sys.stderr)
    return EXIT_INVALID_INPUT


def _add_transaction(storage: JsonStorage, args: argparse.Namespace) -> int:
    try:
        date = _parse_date(args.date) if args.date else datetime.date.today()
        transaction = Transaction(date, _parse_amount(args.amount), args.category, args.description)
    except (ValueError, InvalidOperation) as error:
        return _print_error(error)
    saved = storage.add(transaction)
    print(f"Transaction {saved.id} saved.")
    return EXIT_OK


def _changes_from_args(args: argparse.Namespace) -> dict[str, object]:
    changes: dict[str, object] = {}
    if args.amount is not None:
        changes["amount"] = _parse_amount(args.amount)
    if args.category is not None:
        changes["category"] = args.category
    if args.description is not None:
        changes["description"] = args.description
    if args.date is not None:
        changes["date"] = _parse_date(args.date)
    return changes


def _edit_transaction(storage: JsonStorage, args: argparse.Namespace) -> int:
    if all(value is None for value in (args.amount, args.category, args.description, args.date)):
        return _print_error(
            "Nothing to change, use --amount, --category, --description or --date"
        )
    try:
        changes = _changes_from_args(args)
    except (ValueError, InvalidOperation) as error:
        return _print_error(error)
    try:
        transaction = storage.get(args.transaction_id)
    except UnknownTransactionId as error:
        return _print_error(error)
    try:
        updated = dataclasses.replace(transaction, **changes)
    except ValueError as error:
        return _print_error(error)
    storage.update(updated)
    print(f"Transaction {updated.id} updated.")
    return EXIT_OK


def _delete_transaction(storage: JsonStorage, args: argparse.Namespace) -> int:
    try:
        deleted = storage.delete(args.transaction_id)
    except UnknownTransactionId as error:
        return _print_error(error)
    print(f"Transaction {deleted.id} deleted.")
    return EXIT_OK


def _format_list_line(
    id_text: str, date_text: str, category: str, amount_text: str, description: str
) -> str:
    return (
        f"{id_text:>{ID_COLUMN_WIDTH}}{COLUMN_GAP}"
        f"{date_text:<{DATE_COLUMN_WIDTH}}{COLUMN_GAP}"
        f"{category:<{CATEGORY_COLUMN_WIDTH}}"
        f"{amount_text:>{AMOUNT_COLUMN_WIDTH}}{COLUMN_GAP}"
        f"{description}"
    ).rstrip()


def _list_transactions(storage: JsonStorage, args: argparse.Namespace) -> int:
    try:
        year, month = parse_month(args.month) if args.month is not None else (None, None)
    except ValueError as error:
        return _print_error(error)
    all_transactions = storage.all()
    try:
        transactions = filter_transactions(all_transactions, year, month, args.category)
    except ValueError as error:
        return _print_error(error)
    if not transactions:
        print("No transactions found.")
        return EXIT_OK
    print(_format_list_line("ID", "Date", "Category", "Amount", "Description"))
    for transaction in transactions:
        print(
            _format_list_line(
                str(transaction.id),
                transaction.date.isoformat(),
                transaction.category,
                format_amount(transaction.amount),
                transaction.description,
            )
        )
    return EXIT_OK


def _format_report_line(label: str, total: Decimal, percentage: Decimal) -> str:
    return (
        f"{label:<{CATEGORY_COLUMN_WIDTH}}"
        f"{format_amount(total):>{AMOUNT_COLUMN_WIDTH}}"
        f"{format_percentage(percentage):>{PERCENTAGE_COLUMN_WIDTH}}"
    )


def _format_balance_line(label: str, amount: Decimal) -> str:
    return f"{label:<{CATEGORY_COLUMN_WIDTH}}{format_amount(amount):>{AMOUNT_COLUMN_WIDTH}}"


def _show_report(storage: JsonStorage, args: argparse.Namespace) -> int:
    if is_year(args.period):
        return _show_yearly_report(storage, args)
    return _show_monthly_report(storage, args)


def _show_monthly_report(storage: JsonStorage, args: argparse.Namespace) -> int:
    try:
        year, month = parse_month(args.period)
    except ValueError as error:
        return _print_error(error)
    transactions = storage.all()
    balance = monthly_balance(transactions, year, month)
    if balance.is_empty:
        print(f"No transactions in {args.period}.")
        return EXIT_OK
    report = monthly_expense_report(transactions, year, month)
    print(f"Report {args.period}")
    if report.rows:
        for row in report.rows:
            print(_format_report_line(row.category, row.total, row.percentage))
        print(_format_report_line("Total", report.total, Decimal("100")))
    else:
        print("No expenses.")
    print()
    print(_format_balance_line("Income", balance.income))
    print(_format_balance_line("Expenses", balance.expenses))
    print(_format_balance_line("Balance", balance.net))
    return EXIT_OK


def _format_yearly_line(label: str, income: str, expenses: str, balance: str) -> str:
    width = YEARLY_AMOUNT_COLUMN_WIDTH
    return f"{label:<{PERIOD_COLUMN_WIDTH}}{income:>{width}}{expenses:>{width}}{balance:>{width}}"


def _show_yearly_report(storage: JsonStorage, args: argparse.Namespace) -> int:
    try:
        year = parse_year(args.period)
    except ValueError as error:
        return _print_error(error)
    report = yearly_report(storage.all(), year)
    if report.total.is_empty:
        print(f"No transactions in {year:04}.")
        return EXIT_OK
    print(f"Report {year:04}")
    print(_format_yearly_line("Month", "Income", "Expenses", "Balance"))
    for monthly in report.months:
        print(_format_balance_row(f"{year:04}-{monthly.month:02}", monthly.balance))
    print(_format_balance_row("Total", report.total))
    return EXIT_OK


def _format_balance_row(label: str, balance: Balance) -> str:
    return _format_yearly_line(
        label,
        format_amount(balance.income),
        format_amount(balance.expenses),
        format_amount(balance.net),
    )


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


def _serve(storage: JsonStorage, args: argparse.Namespace) -> int:
    port = args.port
    if not MIN_PORT <= port <= MAX_PORT:
        return _print_error(f"Invalid port '{port}', expected {MIN_PORT}-{MAX_PORT}")
    try:
        server = make_server(HOST, port, create_app(storage))
    except OSError:
        return _print_error(f"Cannot start server on port {port}")
    print(f"Serving on http://{HOST}:{port}/ (press Ctrl+C to stop)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Server stopped.")
    finally:
        server.server_close()
    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    storage = JsonStorage(args.file)
    if args.command == "new":
        return _add_transaction(storage, args)
    if args.command == "edit":
        return _edit_transaction(storage, args)
    if args.command == "delete":
        return _delete_transaction(storage, args)
    if args.command == "import":
        return _import_transactions(storage, args)
    if args.command == "report":
        return _show_report(storage, args)
    if args.command == "serve":
        return _serve(storage, args)
    return _list_transactions(storage, args)


if __name__ == "__main__":
    sys.exit(main())
