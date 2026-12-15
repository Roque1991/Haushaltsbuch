import ast
import datetime
import importlib
import sys
from decimal import Decimal
from pathlib import Path

import pytest

import haushaltsbuch
from haushaltsbuch.models import InvalidTransaction


@pytest.fixture
def formatting():
    return importlib.import_module("haushaltsbuch.formatting")


@pytest.mark.parametrize(
    ("amount", "expected"),
    [
        ("-1234567.89", "-1.234.567,89 €"),
        ("1500.00", "1.500,00 €"),
        ("-0.05", "-0,05 €"),
    ],
)
def test_format_amount_edge_cases(formatting, amount, expected):
    assert formatting.format_amount(Decimal(amount)) == expected


def test_format_amount_uses_german_separators_and_euro_sign(formatting):
    assert formatting.format_amount(Decimal("-1250.00")) == "-1.250,00 €"
    assert formatting.format_amount(Decimal("12.5")) == "12,50 €"


def test_format_percentage_uses_comma_and_space(formatting):
    assert formatting.format_percentage(Decimal("72.0")) == "72,0 %"


def test_parse_month_returns_year_and_month(formatting):
    assert formatting.parse_month("2026-03") == (2026, 3)


@pytest.mark.parametrize("text", ["2026-3", "2026-13", "march", "0000-01"])
def test_parse_month_rejects_invalid_text(formatting, text):
    with pytest.raises(ValueError) as error:
        formatting.parse_month(text)
    assert str(error.value) == f"Invalid month '{text}', expected YYYY-MM"


@pytest.mark.parametrize(
    ("text", "expected"),
    [("2026", True), ("202", False), ("2026-03", False)],
)
def test_is_year_accepts_only_four_digits(formatting, text, expected):
    assert formatting.is_year(text) is expected


def test_parse_year_returns_year(formatting):
    assert formatting.parse_year("2026") == 2026


def test_parse_year_rejects_year_0000(formatting):
    with pytest.raises(ValueError) as error:
        formatting.parse_year("0000")
    assert str(error.value) == "Invalid year '0000', expected YYYY"


def test_formatting_imports_only_stdlib_and_models():
    source = Path(haushaltsbuch.__file__).parent / "formatting.py"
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
    assert disallowed == []


def test_parse_transaction_returns_transaction_without_id(formatting):
    transaction = formatting.parse_transaction("2026-03-05", "-12.50", "groceries", "shopping")
    assert transaction.id is None
    assert transaction.date == datetime.date(2026, 3, 5)
    assert transaction.amount == Decimal("-12.50")
    assert transaction.category == "groceries"
    assert transaction.description == "shopping"


@pytest.mark.parametrize("text", ["-12,50", "abc", ""])
def test_parse_transaction_rejects_invalid_amount(formatting, text):
    with pytest.raises(ValueError) as error:
        formatting.parse_transaction("2026-03-05", text, "groceries", "")
    assert str(error.value) == f"Invalid amount '{text}'"


@pytest.mark.parametrize("text", ["2026-13-01", ""])
def test_parse_transaction_rejects_invalid_date(formatting, text):
    with pytest.raises(ValueError) as error:
        formatting.parse_transaction(text, "-12.50", "groceries", "")
    assert str(error.value) == f"Invalid date '{text}', expected YYYY-MM-DD"


def test_parse_transaction_unknown_category_raises_invalid_transaction(formatting):
    with pytest.raises(InvalidTransaction, match="unknown category 'hobby'"):
        formatting.parse_transaction("2026-03-05", "-12.50", "hobby", "")


@pytest.mark.parametrize(
    ("imported", "skipped", "expected"),
    [
        (1, 1, "Imported 1 transaction, skipped 1 line."),
        (1, 0, "Imported 1 transaction, skipped 0 lines."),
        (0, 1, "Imported 0 transactions, skipped 1 line."),
        (2, 2, "Imported 2 transactions, skipped 2 lines."),
        (0, 0, "Imported 0 transactions, skipped 0 lines."),
    ],
)
def test_format_import_summary(formatting, imported, skipped, expected):
    assert formatting.format_import_summary(imported, skipped) == expected


def test_format_csv_line_error(formatting):
    assert formatting.format_csv_line_error(4, "invalid amount 'abc'") == (
        "line 4: invalid amount 'abc'"
    )


def test_format_cannot_read_file(formatting):
    assert formatting.format_cannot_read_file("march.csv") == "Cannot read file 'march.csv'"


@pytest.mark.parametrize("action", ["saved", "updated", "deleted"])
def test_format_transaction_action(formatting, action):
    assert formatting.format_transaction_action(7, action) == f"Transaction 7 {action}."
