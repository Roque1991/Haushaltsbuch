"""Formatting, parsing and messages shared by the command line and the web view."""

import datetime
import re
from decimal import Decimal, InvalidOperation

from haushaltsbuch.models import Transaction


def format_amount(amount: Decimal) -> str:
    """Format an amount like -1.234,50 €."""
    english = f"{amount:,.2f}"
    return english.translate(str.maketrans(",.", ".,")) + " €"


def format_percentage(percentage: Decimal) -> str:
    """Format a percentage like 72,0 %."""
    return f"{percentage:.1f}".replace(".", ",") + " %"


def parse_month(text: str) -> tuple[int, int]:
    """Parse YYYY-MM into a year and a month."""
    error = ValueError(f"Invalid month '{text}', expected YYYY-MM")
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}", text):
        raise error
    year, month = int(text[:4]), int(text[5:])
    try:
        datetime.date(year, month, 1)
    except ValueError:
        raise error from None
    return year, month


def is_year(text: str) -> bool:
    """Tell whether the text consists of exactly four digits."""
    return re.fullmatch(r"[0-9]{4}", text) is not None


def parse_year(text: str) -> int:
    """Parse YYYY into a year."""
    error = ValueError(f"Invalid year '{text}', expected YYYY")
    if not is_year(text):
        raise error
    year = int(text)
    try:
        datetime.date(year, 1, 1)
    except ValueError:
        raise error from None
    return year


def parse_transaction(
    date_text: str, amount_text: str, category: str, description: str
) -> Transaction:
    """Turn input texts into a transaction without an ID."""
    try:
        date = datetime.date.fromisoformat(date_text)
    except ValueError:
        raise ValueError(f"Invalid date '{date_text}', expected YYYY-MM-DD") from None
    try:
        amount = Decimal(amount_text)
    except InvalidOperation:
        raise ValueError(f"Invalid amount '{amount_text}'") from None
    return Transaction(date, amount, category, description)


def format_transaction_action(transaction_id: int, action: str) -> str:
    """Format the confirmation of an action like saved, updated or deleted."""
    return f"Transaction {transaction_id} {action}."


def format_import_summary(imported: int, skipped: int) -> str:
    """Format how many transactions were imported and how many lines were skipped."""
    transactions = "transaction" if imported == 1 else "transactions"
    lines = "line" if skipped == 1 else "lines"
    return f"Imported {imported} {transactions}, skipped {skipped} {lines}."


def format_csv_line_error(line_number: int, reason: str) -> str:
    """Format the error of a single CSV line."""
    return f"line {line_number}: {reason}"


def format_cannot_read_file(file_name: str) -> str:
    """Format the message for a file that cannot be read."""
    return f"Cannot read file '{file_name}'"
