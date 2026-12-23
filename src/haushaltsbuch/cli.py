"""Command line interface of haushaltsbuch, e.g. new, list, report, import, export, serve."""

import argparse
import csv
import dataclasses
import datetime
import sys
from decimal import Decimal
from pathlib import Path
from wsgiref.simple_server import make_server

from haushaltsbuch.formatting import (
    format_amount,
    format_cannot_read_file,
    format_csv_line_error,
    format_import_summary,
    format_percentage,
    format_transaction_action,
    is_year,
    parse_month,
    parse_transaction,
    parse_year,
)
from haushaltsbuch.reports import (
    Balance,
    filter_transactions,
    monthly_balance,
    monthly_expense_report,
    yearly_report,
)
from haushaltsbuch.storage import (
    JsonStorage,
    UnknownTransactionId,
    format_csv_transactions,
    parse_csv_transactions,
    write_text_atomically,
)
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

    export = commands.add_parser("export", help="export transactions to a CSV file")
    export.add_argument("csv_file", help="path to the CSV file")
    export.add_argument("--month", default=None, help="YYYY-MM")
    export.add_argument("--force", action="store_true", help="overwrite an existing file")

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


def _print_error(message: object) -> int:
    print(f"Error: {message}", file=sys.stderr)
    return EXIT_INVALID_INPUT


def _add_transaction(storage: JsonStorage, args: argparse.Namespace) -> int:
    date_text = args.date or datetime.date.today().isoformat()
    try:
        transaction = parse_transaction(date_text, args.amount, args.category, args.description)
    except ValueError as error:
        return _print_error(error)
    saved = storage.add(transaction)
    print(format_transaction_action(saved.id, "saved"))
    return EXIT_OK


def _edit_transaction(storage: JsonStorage, args: argparse.Namespace) -> int:
    if all(value is None for value in (args.amount, args.category, args.description, args.date)):
        return _print_error("Nothing to change, use --amount, --category, --description or --date")
    try:
        existing = storage.get(args.transaction_id)
    except UnknownTransactionId as error:
        return _print_error(error)
    try:
        parsed = parse_transaction(
            args.date if args.date is not None else existing.date.isoformat(),
            args.amount if args.amount is not None else str(existing.amount),
            args.category if args.category is not None else existing.category,
            args.description if args.description is not None else existing.description,
        )
    except ValueError as error:
        return _print_error(error)
    updated = dataclasses.replace(parsed, id=existing.id)
    storage.update(updated)
    print(format_transaction_action(updated.id, "updated"))
    return EXIT_OK


def _delete_transaction(storage: JsonStorage, args: argparse.Namespace) -> int:
    try:
        deleted = storage.delete(args.transaction_id)
    except UnknownTransactionId as error:
        return _print_error(error)
    print(format_transaction_action(deleted.id, "deleted"))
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


def _import_transactions(storage: JsonStorage, args: argparse.Namespace) -> int:
    try:
        text = Path(args.csv_file).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return _print_error(format_cannot_read_file(args.csv_file))
    try:
        result = parse_csv_transactions(text)
    except csv.Error:
        return _print_error(format_cannot_read_file(args.csv_file))
    except ValueError as error:
        return _print_error(error)
    for line_error in result.errors:
        _print_error(format_csv_line_error(line_error.line_number, line_error.reason))
    storage.add_all(result.transactions)
    print(format_import_summary(len(result.transactions), len(result.errors)))
    return EXIT_INVALID_INPUT if result.errors else EXIT_OK


def _format_export_summary(count: int, path: str) -> str:
    noun = "transaction" if count == 1 else "transactions"
    return f"Exported {count} {noun} to '{path}'."


def _export_transactions(storage: JsonStorage, args: argparse.Namespace) -> int:
    try:
        year, month = parse_month(args.month) if args.month is not None else (None, None)
    except ValueError as error:
        return _print_error(error)
    target = Path(args.csv_file)
    if target.resolve() == Path(args.file).resolve():
        return _print_error("Cannot export to the transaction file itself")
    if target.is_dir():
        return _print_error(f"Cannot write file '{args.csv_file}'")
    if target.exists() and not args.force:
        return _print_error(f"File '{args.csv_file}' already exists, use --force to overwrite")
    transactions = filter_transactions(storage.all(), year, month, None)
    try:
        write_text_atomically(target, format_csv_transactions(transactions))
    except OSError:
        return _print_error(f"Cannot write file '{args.csv_file}'")
    print(_format_export_summary(len(transactions), args.csv_file))
    return EXIT_OK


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
    if args.command == "export":
        return _export_transactions(storage, args)
    if args.command == "report":
        return _show_report(storage, args)
    if args.command == "serve":
        return _serve(storage, args)
    return _list_transactions(storage, args)


if __name__ == "__main__":
    sys.exit(main())
