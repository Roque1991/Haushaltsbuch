import ast
import datetime
import sys
from decimal import Decimal
from pathlib import Path

import pytest

import haushaltsbuch
from haushaltsbuch.models import Transaction
from haushaltsbuch.reports import filter_transactions, monthly_expense_report


def make(day: str, amount: str, category: str) -> Transaction:
    return Transaction(datetime.date.fromisoformat(day), Decimal(amount), category)


def march_report(transactions):
    return monthly_expense_report(transactions, 2026, 3)


def example_transactions():
    return [
        make("2026-03-01", "-900.00", "rent"),
        make("2026-03-05", "-200.00", "groceries"),
        make("2026-03-12", "-100.00", "groceries"),
        make("2026-03-20", "-50.00", "transport"),
        make("2026-03-25", "2500.00", "salary"),
    ]


def test_sums_expenses_per_category():
    report = march_report(
        [make("2026-03-05", "-200.00", "groceries"), make("2026-03-12", "-100.00", "groceries")]
    )
    assert [(row.category, row.total) for row in report.rows] == [("groceries", Decimal("-300.00"))]


def test_total_is_sum_of_all_expenses():
    assert march_report(example_transactions()).total == Decimal("-1250.00")


def test_ignores_transactions_from_other_months():
    report = march_report(
        [
            make("2026-02-28", "-10.00", "rent"),
            make("2026-04-01", "-20.00", "rent"),
            make("2026-03-15", "-5.00", "rent"),
        ]
    )
    assert report.total == Decimal("-5.00")


def test_ignores_same_month_of_other_year():
    report = march_report([make("2025-03-10", "-10.00", "rent")])
    assert report.rows == ()


def test_includes_first_and_last_day_of_month():
    report = march_report(
        [make("2026-03-01", "-10.00", "rent"), make("2026-03-31", "-5.00", "rent")]
    )
    assert report.total == Decimal("-15.00")


def test_ignores_income():
    with_income = march_report(example_transactions())
    without_income = march_report(example_transactions()[:-1])
    assert with_income == without_income


def test_only_income_gives_empty_report():
    report = march_report([make("2026-03-25", "2500.00", "salary")])
    assert (report.rows, report.total) == ((), Decimal("0"))


def test_empty_transaction_list_gives_empty_report():
    report = march_report([])
    assert (report.rows, report.total) == ((), Decimal("0"))


def test_categories_without_expenses_are_omitted():
    report = march_report(example_transactions())
    assert {row.category for row in report.rows} == {"rent", "groceries", "transport"}


def test_rows_sorted_by_largest_expense_first():
    report = march_report(example_transactions())
    assert [row.category for row in report.rows] == ["rent", "groceries", "transport"]


def test_equal_totals_sorted_alphabetically():
    report = march_report(
        [
            make("2026-03-01", "-10.00", "transport"),
            make("2026-03-02", "-10.00", "groceries"),
            make("2026-03-03", "-10.00", "leisure"),
        ]
    )
    assert [row.category for row in report.rows] == ["groceries", "leisure", "transport"]


def test_percentages_of_example():
    report = march_report(example_transactions())
    assert [row.percentage for row in report.rows] == [
        Decimal("72.0"),
        Decimal("24.0"),
        Decimal("4.0"),
    ]


def test_three_equal_expenses_give_33_3_percent_each():
    report = march_report(
        [
            make("2026-03-01", "-10.00", "rent"),
            make("2026-03-02", "-10.00", "groceries"),
            make("2026-03-03", "-10.00", "transport"),
        ]
    )
    assert [row.percentage for row in report.rows] == [Decimal("33.3")] * 3


def test_percentage_rounds_half_up():
    report = march_report(
        [make("2026-03-01", "-39.98", "rent"), make("2026-03-02", "-0.02", "groceries")]
    )
    assert [row.percentage for row in report.rows] == [Decimal("100.0"), Decimal("0.1")]


def test_amounts_and_percentages_are_exact_decimals():
    report = march_report(
        [make("2026-03-01", "-0.10", "rent"), make("2026-03-02", "-0.20", "rent")]
    )
    row = report.rows[0]
    assert row.total == Decimal("-0.30")
    assert all(isinstance(v, Decimal) for v in (row.total, row.percentage, report.total))


@pytest.mark.parametrize("month", [0, 13])
def test_invalid_month_raises_value_error(month):
    with pytest.raises(ValueError):
        monthly_expense_report([], 2026, month)


def test_invalid_year_raises_value_error():
    with pytest.raises(ValueError):
        monthly_expense_report([], 0, 3)


def test_reports_module_imports_only_models_and_stdlib():
    source = Path(haushaltsbuch.__file__).parent / "reports.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    imported_modules = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_modules.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported_modules.append("." * node.level + (node.module or ""))
    allowed = sys.stdlib_module_names | {"haushaltsbuch.models"}
    disallowed = [
        module
        for module in imported_modules
        if module.split(".")[0] not in allowed and module != "haushaltsbuch.models"
    ]
    called = {
        node.func.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    }
    assert disallowed == []
    assert not called & {"print", "open"}


def make_with_id(id: int, day: str, category: str = "groceries") -> Transaction:
    return Transaction(
        datetime.date.fromisoformat(day), Decimal("-10.00"), category, id=id
    )


def filter_example():
    return [
        make_with_id(1, "2026-03-05"),
        make_with_id(2, "2026-02-28"),
        make_with_id(3, "2026-04-01"),
        make_with_id(4, "2025-03-05"),
        make_with_id(5, "2026-03-10", "rent"),
    ]


def ids(transactions):
    return [transaction.id for transaction in transactions]


def test_filter_without_filters_returns_all_transactions():
    assert sorted(ids(filter_transactions(filter_example()))) == [1, 2, 3, 4, 5]


def test_filter_by_month_excludes_other_months_and_years():
    assert ids(filter_transactions(filter_example(), year=2026, month=3)) == [1, 5]


def test_filter_by_category():
    assert ids(filter_transactions(filter_example(), category="rent")) == [5]


def test_filter_by_month_and_category_combined():
    result = filter_transactions(filter_example(), year=2026, month=3, category="groceries")
    assert ids(result) == [1]


def test_filter_sorts_by_date_then_id():
    transactions = [
        make_with_id(7, "2026-03-05"),
        make_with_id(1, "2026-04-01"),
        make_with_id(3, "2026-03-05"),
        make_with_id(2, "2026-02-01"),
    ]
    assert ids(filter_transactions(transactions)) == [2, 3, 7, 1]


def test_filter_empty_list_returns_empty_list():
    assert filter_transactions([]) == []


def test_filter_does_not_modify_input_list():
    transactions = [make_with_id(2, "2026-03-05"), make_with_id(1, "2026-01-01")]
    snapshot = list(transactions)
    filter_transactions(transactions, year=2026, month=3)
    assert transactions == snapshot


@pytest.mark.parametrize("month", [0, 13])
def test_filter_invalid_month_raises_value_error(month):
    with pytest.raises(ValueError):
        filter_transactions(filter_example(), year=2026, month=month)


def test_filter_invalid_year_raises_value_error():
    with pytest.raises(ValueError):
        filter_transactions(filter_example(), year=0, month=3)


def test_filter_year_without_month_raises_value_error():
    with pytest.raises(ValueError):
        filter_transactions(filter_example(), year=2026)


def test_filter_month_without_year_raises_value_error():
    with pytest.raises(ValueError):
        filter_transactions(filter_example(), month=3)


def test_filter_unknown_category_raises_value_error():
    with pytest.raises(ValueError):
        filter_transactions(filter_example(), category="hobby")
