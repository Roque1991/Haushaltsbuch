"""Reports over transactions. Pure calculations, no file access and no output."""

import datetime
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from haushaltsbuch.models import Transaction, validate_category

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


@dataclass(frozen=True)
class Balance:
    """Income and expenses of a period. Expenses are negative."""

    income: Decimal
    expenses: Decimal

    @property
    def net(self) -> Decimal:
        return self.income + self.expenses

    @property
    def is_empty(self) -> bool:
        return not self.income and not self.expenses


@dataclass(frozen=True)
class MonthlyBalance:
    """The balance of one month of a year."""

    month: int
    balance: Balance


@dataclass(frozen=True)
class YearlyReport:
    """The balance of each of the twelve months of a year and of the whole year."""

    year: int
    months: tuple[MonthlyBalance, ...]
    total: Balance


def _validate_month(year: int, month: int) -> None:
    datetime.date(year, month, 1)


def filter_transactions(
    transactions: Iterable[Transaction],
    year: int | None = None,
    month: int | None = None,
    category: str | None = None,
) -> list[Transaction]:
    """Return the matching transactions sorted by date, then id."""
    if (year is None) != (month is None):
        raise ValueError("year and month must be given together")
    if year is not None and month is not None:
        _validate_month(year, month)
    if category is not None:
        validate_category(category)
    return sorted(
        (
            transaction
            for transaction in transactions
            if _matches(transaction, year, month, category)
        ),
        key=lambda transaction: (transaction.date, transaction.id or 0),
    )


def _matches(
    transaction: Transaction, year: int | None, month: int | None, category: str | None
) -> bool:
    in_month = year is None or (
        transaction.date.year == year and transaction.date.month == month
    )
    return in_month and (category is None or transaction.category == category)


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


def _validate_year(year: int) -> None:
    datetime.date(year, 1, 1)


def _balance_of(amounts: Iterable[Decimal]) -> Balance:
    income = Decimal("0")
    expenses = Decimal("0")
    for amount in amounts:
        if amount > 0:
            income += amount
        else:
            expenses += amount
    return Balance(income, expenses)


def monthly_balance(transactions: Iterable[Transaction], year: int, month: int) -> Balance:
    """Sum the income and the expenses of the given month."""
    _validate_month(year, month)
    return _balance_of(
        transaction.amount
        for transaction in transactions
        if transaction.date.year == year and transaction.date.month == month
    )


def yearly_report(transactions: Iterable[Transaction], year: int) -> YearlyReport:
    """Sum income and expenses for each month of the given year and for the year."""
    _validate_year(year)
    amounts_by_month: defaultdict[int, list[Decimal]] = defaultdict(list)
    for transaction in transactions:
        if transaction.date.year == year:
            amounts_by_month[transaction.date.month].append(transaction.amount)
    months = tuple(
        MonthlyBalance(month, _balance_of(amounts_by_month[month])) for month in range(1, 13)
    )
    total = _balance_of(amount for amounts in amounts_by_month.values() for amount in amounts)
    return YearlyReport(year, months, total)
