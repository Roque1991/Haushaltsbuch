import ast
import importlib
import sys
from decimal import Decimal
from pathlib import Path

import pytest

import haushaltsbuch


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
