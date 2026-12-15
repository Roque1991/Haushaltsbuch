"""Formatting of amounts and percentages and parsing of months and years."""

import datetime
import re
from decimal import Decimal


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
