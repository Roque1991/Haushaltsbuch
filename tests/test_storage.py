import ast
import csv
import datetime
import sys
from decimal import Decimal
from pathlib import Path

import pytest

import haushaltsbuch
from haushaltsbuch import storage
from haushaltsbuch.models import Transaction
from haushaltsbuch.storage import JsonStorage


def test_missing_file_means_no_transactions(tmp_path):
    assert JsonStorage(tmp_path / "missing.json").all() == []


def test_added_transaction_can_be_loaded_again(tmp_path):
    path = tmp_path / "book.json"
    transaction = Transaction(
        datetime.date(2026, 12, 1), Decimal("-0.10"), "leisure", "chewing gum"
    )
    JsonStorage(path).add(transaction)
    assert JsonStorage(path).all() == [transaction]


HEADER = "date,amount,category,description\n"
HEADER_MESSAGE = "Invalid header, expected date,amount,category,description"


def _transaction(day, amount, category="groceries", description=""):
    return Transaction(datetime.date(2026, 3, day), Decimal(amount), category, description)


def test_parse_csv_returns_valid_transactions_in_file_order():
    text = HEADER + "2026-03-01,-900.00,rent,March rent\n2026-03-05,-12.50,groceries,Bakery\n"
    result = storage.parse_csv_transactions(text)
    assert result.transactions == [
        _transaction(1, "-900.00", "rent", "March rent"),
        _transaction(5, "-12.50", "groceries", "Bakery"),
    ]
    assert result.errors == []


def test_parse_csv_reads_quoted_description_with_comma():
    text = HEADER + '2026-03-03,-45.90,groceries,"Market, weekly shopping"\n'
    result = storage.parse_csv_transactions(text)
    expected = _transaction(3, "-45.90", "groceries", "Market, weekly shopping")
    assert result.transactions == [expected]


def test_parse_csv_accepts_empty_description():
    result = storage.parse_csv_transactions(HEADER + "2026-03-31,2500.00,salary,\n")
    assert result.transactions[0].description == ""
    assert result.errors == []


def test_parse_csv_skips_empty_lines_without_error():
    text = HEADER + "\n2026-03-05,-12.50,groceries,Bakery\n\n"
    result = storage.parse_csv_transactions(text)
    assert len(result.transactions) == 1
    assert result.errors == []


def test_parse_csv_line_numbers_count_empty_lines():
    text = HEADER + "\n2026-03-05,abc,groceries,Bakery\n"
    result = storage.parse_csv_transactions(text)
    assert result.errors == [storage.CsvLineError(3, "invalid amount 'abc'")]


def test_parse_csv_reports_start_line_of_multiline_record():
    text = HEADER + '2026-03-05,abc,groceries,"two\nlines"\n'
    result = storage.parse_csv_transactions(text)
    assert result.errors == [storage.CsvLineError(2, "invalid amount 'abc'")]


def test_parse_csv_reports_whitespace_only_line_as_wrong_field_count():
    result = storage.parse_csv_transactions(HEADER + "   \n")
    assert result.errors == [storage.CsvLineError(2, "expected 4 fields, got 1")]


def test_parse_csv_reports_wrong_field_count_with_line_number():
    result = storage.parse_csv_transactions(HEADER + "2026-03-01,-9.00,rent\n")
    assert result.errors == [storage.CsvLineError(2, "expected 4 fields, got 3")]


def test_parse_csv_reports_too_many_fields_with_line_number():
    result = storage.parse_csv_transactions(HEADER + "2026-03-01,-9.00,rent,a,b\n")
    assert result.errors == [storage.CsvLineError(2, "expected 4 fields, got 5")]


def test_parse_csv_reports_invalid_date_with_line_number():
    result = storage.parse_csv_transactions(HEADER + "2026-13-01,-9.00,rent,x\n")
    assert result.errors == [storage.CsvLineError(2, "invalid date '2026-13-01'")]


def test_parse_csv_reports_invalid_amount_with_line_number():
    result = storage.parse_csv_transactions(HEADER + "2026-03-01,abc,rent,x\n")
    assert result.errors == [storage.CsvLineError(2, "invalid amount 'abc'")]


def test_parse_csv_reports_unknown_category_with_line_number():
    result = storage.parse_csv_transactions(HEADER + "2026-03-01,-9.00,hobby,x\n")
    assert result.errors == [storage.CsvLineError(2, "unknown category 'hobby'")]


@pytest.mark.parametrize(
    "amount, reason",
    [
        ("0", "Amount must not be 0"),
        ("-1.234", "Amount has more than 2 decimal places: -1.234"),
    ],
)
def test_parse_csv_reports_amount_rejected_by_transaction(amount, reason):
    result = storage.parse_csv_transactions(HEADER + f"2026-03-01,{amount},rent,x\n")
    assert result.errors == [storage.CsvLineError(2, reason)]


def test_parse_csv_keeps_valid_line_after_invalid_line():
    text = HEADER + "2026-03-01,abc,rent,x\n2026-03-02,-5.00,rent,y\n"
    result = storage.parse_csv_transactions(text)
    assert result.transactions == [_transaction(2, "-5.00", "rent", "y")]
    assert len(result.errors) == 1


def test_parse_csv_with_only_header_returns_nothing():
    result = storage.parse_csv_transactions(HEADER)
    assert result.transactions == []
    assert result.errors == []


@pytest.mark.parametrize(
    "text",
    [
        "amount,date,category,description\n",
        "date,amount,category,description,extra\n",
        "2026-03-01,-9.00,rent,x\n",
    ],
)
def test_parse_csv_rejects_wrong_header(text):
    with pytest.raises(ValueError, match=HEADER_MESSAGE):
        storage.parse_csv_transactions(text)


def test_parse_csv_rejects_empty_text():
    with pytest.raises(ValueError, match=HEADER_MESSAGE):
        storage.parse_csv_transactions("")


def test_parse_csv_raises_csv_error_for_oversized_field():
    oversized = "x" * (csv.field_size_limit() + 1)
    with pytest.raises(csv.Error):
        storage.parse_csv_transactions(HEADER + f"2026-03-01,-9.00,rent,{oversized}\n")


def test_add_all_appends_to_existing_transactions_in_order(tmp_path):
    book = JsonStorage(tmp_path / "book.json")
    old = _transaction(1, "-1.00")
    first = _transaction(2, "-2.00")
    second = _transaction(3, "-3.00")
    book.add(old)
    book.add_all([first, second])
    assert book.all() == [old, first, second]


def test_add_all_writes_file_once(tmp_path, monkeypatch):
    book = JsonStorage(tmp_path / "book.json")
    book.add(_transaction(1, "-1.00"))
    original_write_text = Path.write_text
    calls = []

    def counting_write_text(self, *args, **kwargs):
        calls.append(self)
        return original_write_text(self, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", counting_write_text)
    book.add_all([_transaction(2, "-2.00"), _transaction(3, "-3.00")])
    assert len(calls) == 1


def test_add_all_with_empty_list_does_not_create_file(tmp_path):
    path = tmp_path / "book.json"
    JsonStorage(path).add_all([])
    assert not path.exists()


def test_storage_imports_only_stdlib_and_models():
    source = Path(haushaltsbuch.__file__).parent / "storage.py"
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
