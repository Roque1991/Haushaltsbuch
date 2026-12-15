import ast
import datetime
import sys
from decimal import Decimal
from pathlib import Path

import pytest

import haushaltsbuch
from haushaltsbuch import reports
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


def balance_example():
    return [
        make("2026-03-01", "-900.00", "rent"),
        make("2026-03-05", "-200.00", "groceries"),
        make("2026-03-12", "-100.00", "groceries"),
        make("2026-03-20", "-50.00", "transport"),
        make("2026-03-25", "2500.00", "salary"),
    ]


def march_balance(transactions):
    return reports.monthly_balance(transactions, 2026, 3)


def test_monthly_balance_of_example():
    balance = march_balance(balance_example())
    assert (balance.income, balance.expenses, balance.net) == (
        Decimal("2500.00"),
        Decimal("-1250.00"),
        Decimal("1250.00"),
    )


def test_monthly_balance_ignores_other_months_and_years():
    balance = march_balance(
        [
            make("2026-02-28", "-10.00", "rent"),
            make("2026-04-01", "20.00", "salary"),
            make("2025-03-10", "-30.00", "rent"),
            make("2026-03-15", "-5.00", "rent"),
        ]
    )
    assert (balance.income, balance.expenses) == (Decimal("0"), Decimal("-5.00"))


def test_monthly_balance_only_income_has_zero_expenses():
    balance = march_balance([make("2026-03-25", "2500.00", "salary")])
    assert (balance.expenses, balance.net) == (Decimal("0"), Decimal("2500.00"))


def test_monthly_balance_only_expenses_has_zero_income():
    balance = march_balance([make("2026-03-01", "-900.00", "rent")])
    assert balance.income == Decimal("0")


def test_monthly_balance_can_be_negative():
    balance = march_balance(
        [make("2026-03-01", "-900.00", "rent"), make("2026-03-25", "100.00", "salary")]
    )
    assert balance.net == Decimal("-800.00")


def test_monthly_balance_empty_list_is_empty():
    balance = march_balance([])
    assert balance.is_empty
    assert (balance.income, balance.expenses, balance.net) == (Decimal("0"),) * 3


def test_monthly_balance_with_transactions_is_not_empty():
    assert not march_balance([make("2026-03-01", "-1.00", "rent")]).is_empty


def test_monthly_balance_amounts_are_exact_decimals():
    balance = march_balance(
        [make("2026-03-01", "-0.10", "rent"), make("2026-03-02", "-0.20", "rent")]
    )
    assert balance.expenses == Decimal("-0.30")
    assert all(isinstance(v, Decimal) for v in (balance.income, balance.expenses, balance.net))


@pytest.mark.parametrize("month", [0, 13])
def test_monthly_balance_invalid_month_raises_value_error(month):
    with pytest.raises(ValueError):
        reports.monthly_balance([], 2026, month)


def test_monthly_balance_invalid_year_raises_value_error():
    with pytest.raises(ValueError):
        reports.monthly_balance([], 0, 3)


def yearly_example():
    return [
        make("2026-01-05", "2500.00", "salary"),
        make("2026-01-06", "-900.00", "rent"),
    ] + balance_example()


def test_yearly_report_has_twelve_months_in_order():
    report = reports.yearly_report([], 2026)
    assert [m.month for m in report.months] == list(range(1, 13))


def test_yearly_report_months_without_transactions_are_zero():
    february = reports.yearly_report(yearly_example(), 2026).months[1]
    assert (february.balance.income, february.balance.expenses) == (Decimal("0"), Decimal("0"))


def test_yearly_report_month_rows_of_example():
    months = reports.yearly_report(yearly_example(), 2026).months
    assert [(m.balance.income, m.balance.expenses) for m in (months[0], months[2])] == [
        (Decimal("2500.00"), Decimal("-900.00")),
        (Decimal("2500.00"), Decimal("-1250.00")),
    ]


def test_yearly_report_total_sums_all_months():
    total = reports.yearly_report(yearly_example(), 2026).total
    assert (total.income, total.expenses, total.net) == (
        Decimal("5000.00"),
        Decimal("-2150.00"),
        Decimal("2850.00"),
    )


def test_yearly_report_ignores_other_years():
    report = reports.yearly_report(
        [
            make("2025-12-31", "-10.00", "rent"),
            make("2027-01-01", "20.00", "salary"),
            make("2026-06-01", "-5.00", "rent"),
        ],
        2026,
    )
    assert (report.total.income, report.total.expenses) == (Decimal("0"), Decimal("-5.00"))


def test_yearly_report_empty_list_total_is_empty():
    assert reports.yearly_report([], 2026).total.is_empty


def test_yearly_report_accepts_single_pass_iterable():
    from_generator = reports.yearly_report((t for t in yearly_example()), 2026)
    assert from_generator == reports.yearly_report(yearly_example(), 2026)


@pytest.mark.parametrize("year", [0, 10000])
def test_yearly_report_invalid_year_raises_value_error(year):
    with pytest.raises(ValueError):
        reports.yearly_report([], year)
