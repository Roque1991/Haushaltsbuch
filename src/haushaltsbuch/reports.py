"""Reports over transactions. Pure calculations, no file access and no output."""

import datetime
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from haushaltsbuch.models import Transaction

PERCENTAGE_PRECISION = Decimal("0.1")


@dataclass(frozen=True)
class CategoryExpense:
    """One report row: the expenses of a category and its share of all expenses."""

    category: str
    total: Decimal
    percentage: Decimal


@dataclass(frozen=True)
class MonthlyReport:
    """Expenses of one month per category. Totals are negative."""

    year: int
    month: int
    rows: tuple[CategoryExpense, ...]
    total: Decimal


def _validate_month(year: int, month: int) -> None:
    datetime.date(year, month, 1)


def monthly_expense_report(
    transactions: Iterable[Transaction], year: int, month: int
) -> MonthlyReport:
    """Sum the expenses of the given month per category, largest expense first."""
    _validate_month(year, month)
    totals: defaultdict[str, Decimal] = defaultdict(Decimal)
    for transaction in transactions:
        if _is_expense_in_month(transaction, year, month):
            totals[transaction.category] += transaction.amount
    month_total = sum(totals.values(), Decimal("0"))
    rows = tuple(
        CategoryExpense(category, total, _percentage(total, month_total))
        for total, category in sorted((total, category) for category, total in totals.items())
    )
    return MonthlyReport(year, month, rows, month_total)


def _is_expense_in_month(transaction: Transaction, year: int, month: int) -> bool:
    date = transaction.date
    return transaction.amount < 0 and date.year == year and date.month == month


def _percentage(total: Decimal, month_total: Decimal) -> Decimal:
    return (total / month_total * 100).quantize(PERCENTAGE_PRECISION, ROUND_HALF_UP)
